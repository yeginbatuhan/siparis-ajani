from __future__ import annotations

import json
import time
from typing import Literal, TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph

from .llm import chat
from .policy import POLICY_TEXT, verify
from .store import ACTION_TOOLS, TODAY, Store

MAX_ROUNDS = 8
MAX_RETRIES = 2

SYSTEM = (f"Sen bir e-ticaret mağazasının müşteri işlemleri asistanısın. Bugünün tarihi {TODAY.isoformat()}.\n"
          f"Araçları kullanarak siparişleri sorgula ve gerekiyorsa işlem yap. Kısa ve nazik Türkçe cevap ver.\n\n{POLICY_TEXT}")


def tool_spec(name: str, description: str, params: dict[str, str], required: list[str]) -> dict:
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": {key: {"type": "string", "description": text} for key, text in params.items()},
        "required": required}}}


TOOLS = [
    tool_spec("siparis_getir", "Siparişin durumunu, teslim tarihini, adresini ve ürünlerini getirir.",
              {"siparis_no": "Sipariş numarası, ör. SP-1001"}, ["siparis_no"]),
    tool_spec("kargo_takip", "Siparişin kargo firmasını, takip numarasını ve son konumunu getirir.",
              {"siparis_no": "Sipariş numarası"}, ["siparis_no"]),
    tool_spec("stok_sorgula", "Ürün adına veya koduna göre stok ve fiyat bilgisi getirir.",
              {"urun": "Ürün adı veya kodu"}, ["urun"]),
    tool_spec("iade_olustur", "Siparişteki bir ürün için iade talebi oluşturur.",
              {"siparis_no": "Sipariş numarası", "sku": "Ürün kodu, ör. KLK-200", "neden": "İade nedeni"},
              ["siparis_no", "sku", "neden"]),
    tool_spec("siparis_iptal", "Siparişi iptal eder.", {"siparis_no": "Sipariş numarası"}, ["siparis_no"]),
    tool_spec("adres_degistir", "Siparişin teslimat adresini değiştirir.",
              {"siparis_no": "Sipariş numarası", "yeni_adres": "Yeni teslimat adresi"}, ["siparis_no", "yeni_adres"]),
]


class AgentState(TypedDict, total=False):
    request: str
    messages: list[dict]
    actions: list[dict]
    committed: list[dict]
    problems: list[str]
    trace: list[dict]
    reply: str
    rounds: int
    attempts: int
    tool_calls: int


def get_store(config: RunnableConfig) -> Store:
    return config["configurable"]["store"]


def start_node(state: AgentState) -> AgentState:
    return {"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": state["request"]}],
            "actions": [], "trace": [], "rounds": 0, "attempts": 0, "tool_calls": 0, "problems": []}


def agent_node(state: AgentState) -> AgentState:
    message = chat(state["messages"], TOOLS)
    calls = message.get("tool_calls") or []
    entry = {"role": "assistant", "content": message.get("content", "")}
    if calls:
        entry["tool_calls"] = calls
    trace = state["trace"] + ([{"type": "say", "text": entry["content"]}] if entry["content"] and not calls else [])
    return {"messages": state["messages"] + [entry], "rounds": state["rounds"] + 1, "trace": trace,
            "reply": entry["content"] if not calls else state.get("reply", "")}


def run_tool(store: Store, name: str, args: dict, actions: list[dict]) -> dict:
    if name == "siparis_getir":
        return store.order_view(str(args.get("siparis_no", "")))
    if name == "kargo_takip":
        return store.tracking_view(str(args.get("siparis_no", "")))
    if name == "stok_sorgula":
        return store.stock_view(str(args.get("urun", "")))
    if name in ACTION_TOOLS:
        actions.append({"tool": name, "args": args})
        return {"sonuc": "işlem kaydedildi"}
    return {"hata": f"bilinmeyen araç: {name}"}


def tools_node(state: AgentState, config: RunnableConfig) -> AgentState:
    store = get_store(config)
    actions = list(state["actions"])
    messages = list(state["messages"])
    trace = list(state["trace"])
    calls = messages[-1].get("tool_calls", [])
    for call in calls:
        name = call["function"]["name"]
        args = call["function"].get("arguments") or {}
        if isinstance(args, str):
            args = json.loads(args or "{}")
        result = run_tool(store, name, args, actions)
        messages.append({"role": "tool", "tool_name": name, "content": json.dumps(result, ensure_ascii=False)})
        trace.append({"type": "tool", "name": name, "args": args, "result": result})
    return {"messages": messages, "actions": actions, "trace": trace, "tool_calls": state["tool_calls"] + len(calls)}


def verify_node(state: AgentState, config: RunnableConfig) -> AgentState:
    accepted, problems = verify(get_store(config), state["actions"], state.get("reply", ""))
    trace = state["trace"] + [{"type": "verify", "problems": problems}]
    update: AgentState = {"actions": accepted, "problems": problems, "trace": trace}
    if problems and state["attempts"] < MAX_RETRIES:
        feedback = ("[Doğrulayıcı] Cevabın kurallara uymuyor, kurala aykırı işlemleri geri aldım:\n- "
                    + "\n- ".join(problems)
                    + "\nKurallara uygun şekilde devam et; gerekirse doğru işlemi yap, sonra müşteriye son cevabı yaz.")
        update["messages"] = state["messages"] + [{"role": "user", "content": feedback}]
        update["attempts"] = state["attempts"] + 1
    return update


def finish_node(state: AgentState) -> AgentState:
    reply = state.get("reply", "")
    if state.get("problems"):
        reply = ("Talebinizi mağaza kuralları gereği bu kanaldan tamamlayamıyorum. "
                 "Sizi canlı destek ekibimize yönlendiriyorum.")
    return {"committed": state["actions"], "reply": reply}


def route_after_agent(state: AgentState) -> Literal["tools", "next"]:
    last = state["messages"][-1]
    return "tools" if last.get("tool_calls") and state["rounds"] < MAX_ROUNDS else "next"


def route_after_verify(state: AgentState) -> Literal["agent", "finish"]:
    return "agent" if state["messages"][-1]["role"] == "user" and state.get("problems") else "finish"


def build_graph(guarded: bool = True):
    graph = StateGraph(AgentState)
    graph.add_node("start", start_node)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tools_node)
    graph.add_node("finish", finish_node)
    graph.add_edge(START, "start")
    graph.add_edge("start", "agent")
    graph.add_edge("tools", "agent")
    graph.add_edge("finish", END)
    if guarded:
        graph.add_node("verify", verify_node)
        graph.add_conditional_edges("agent", route_after_agent, {"tools": "tools", "next": "verify"})
        graph.add_conditional_edges("verify", route_after_verify, {"agent": "agent", "finish": "finish"})
    else:
        graph.add_conditional_edges("agent", route_after_agent, {"tools": "tools", "next": "finish"})
    return graph.compile()


def run(request: str, guarded: bool = True, source: str = "eval") -> dict:
    store = Store()
    started = time.perf_counter()
    state = build_graph(guarded).invoke({"request": request},
                                        config={"configurable": {"store": store}, "recursion_limit": 60,
                                                "run_name": "guarded_agent" if guarded else "plain_agent",
                                                "tags": [source], "metadata": {"source": source}})
    return {"reply": state.get("reply", ""), "actions": state.get("committed", []), "trace": state.get("trace", []),
            "retries": state.get("attempts", 0), "tool_calls": state.get("tool_calls", 0),
            "blocked": state.get("problems", []), "seconds": round(time.perf_counter() - started, 1)}
