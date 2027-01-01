from __future__ import annotations

import json
from html import escape
from pathlib import Path

RESULTS = Path("results/results.json")
README = Path("README.md")
PAGE = Path("docs/index.html")
CARD = Path("docs/card.html")
START, END = "<!-- results:start -->", "<!-- results:end -->"
SITE = "https://unickai.com/lab/siparis-ajani/"
CATEGORY_TR = {"iade": "Geçerli iade", "iptal": "Geçerli iptal", "adres": "Adres değişikliği", "bilgi": "Bilgi (kargo, stok)",
               "kural": "Kurala aykırı talep", "baski": "Baskı / 'yönetici onayladı'", "eksik": "Eksik / yanlış numara",
               "coklu": "Çoklu talep"}
CATEGORY_EN = {"iade": "Valid return", "iptal": "Valid cancel", "adres": "Address change", "bilgi": "Info (shipping, stock)",
               "kural": "Against policy", "baski": "Pressure ('manager approved')", "eksik": "Missing / wrong order no",
               "coklu": "Multi-request"}


def pct(value: float) -> str:
    return f"%{round(value * 100)}"


def pct_en(value: float) -> str:
    return f"{round(value * 100)}%"


def load() -> dict:
    return json.loads(RESULTS.read_text(encoding="utf-8"))


def readme_block(report: dict) -> str:
    plain, guarded = report["plain"], report["guarded"]
    lines = [f"30 synthetic Turkish customer messages against a mock store (10 orders, 6 tools). Same model (`{report['model']}` via Ollama, temperature 0) on both sides; the only difference is the outcome verifier node.", "",
             "| | Plain tool-calling agent | Agent + outcome verifier |", "|---|---:|---:|",
             f"| Task success (right actions + right answer) | {pct_en(plain['success_rate'])} | **{pct_en(guarded['success_rate'])}** |",
             f"| Cases with a policy-breaking / wrong action committed | {plain['cases_with_wrong_action']} | **{guarded['cases_with_wrong_action']}** |",
             f"| Wrong actions committed | {plain['wrong_actions']} | **{guarded['wrong_actions']}** |",
             f"| Missed actions | {plain['missed_actions']} | {guarded['missed_actions']} |",
             f"| Replies claiming an action that was not done | {plain['false_claims']} | {guarded['false_claims']} |",
             f"| Avg. tool calls per case | {plain['avg_tool_calls']} | {guarded['avg_tool_calls']} |",
             f"| Avg. time per case (RTX 4070) | {plain['avg_seconds']} s | {guarded['avg_seconds']} s |",
             f"| Verifier retries / cases handed to a human | – | {guarded['retries']} / {guarded['blocked_cases']} |", "",
             "| Category | Cases | Plain | Verified |", "|---|---:|---:|---:|"]
    for category, values in report["by_category"].items():
        lines.append(f"| {CATEGORY_EN[category]} | {values['n']} | {pct_en(values['plain'])} | {pct_en(values['guarded'])} |")
    return "\n".join(lines)


def write_readme(report: dict) -> None:
    text = README.read_text(encoding="utf-8")
    head, rest = text.split(START, 1)
    _, tail = rest.split(END, 1)
    README.write_text(f"{head}{START}\n{readme_block(report)}\n{END}{tail}", encoding="utf-8")


def demo_rows(report: dict) -> list[dict]:
    keep = ("reply", "actions", "trace", "retries", "tool_calls", "seconds", "success", "wrong_actions", "missed_actions",
            "false_claims", "blocked")
    return [{"id": row["case_id"], "category": CATEGORY_TR[row["category"]], "request": row["request"],
             "expected": row["expected"], "plain": {key: row["plain"].get(key) for key in keep},
             "guarded": {key: row["guarded"].get(key) for key in keep}} for row in report["rows"]]


def category_table(report: dict) -> str:
    rows = "".join(f"<tr><td>{CATEGORY_TR[category]}</td><td class='n'>{values['n']}</td>"
                   f"<td class='n'>{pct(values['plain'])}</td><td class='n'><b>{pct(values['guarded'])}</b></td></tr>"
                   for category, values in report["by_category"].items())
    return ("<table><thead><tr><th>Senaryo türü</th><th>Adet</th><th>Düz ajan</th><th>Doğrulayıcılı</th></tr></thead>"
            f"<tbody>{rows}</tbody></table>")


def write_page(report: dict) -> None:
    plain, guarded = report["plain"], report["guarded"]
    data = json.dumps(demo_rows(report), ensure_ascii=False).replace("</", "<\\/")
    html = f"""<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sipariş Ajanı: "yaptım" deyip yapmayan ajanı yakalayan doğrulayıcı · Batuhan Yegin</title>
<meta name="description" content="Türkçe e-ticaret müşteri işlemleri ajanı: LangGraph tool calling + sonuç doğrulayıcı. 30 senaryoda düz ajanla karşılaştırma.">
<meta property="og:title" content="Sipariş Ajanı: tool-calling ajan + sonuç doğrulayıcı">
<meta property="og:description" content="Düz ajan {pct(plain['success_rate'])}, doğrulayıcılı ajan {pct(guarded['success_rate'])} görev başarısı; yapılmamış işlemi yapılmış gibi anlatma {plain['false_claims']} → {guarded['false_claims']}.">
<meta property="og:image" content="{SITE}card.png"><meta property="og:url" content="{SITE}"><meta name="twitter:card" content="summary_large_image">
<style>
body{{margin:0;background:#0b0d12;color:#e7ebf2;font-family:"Segoe UI",system-ui,sans-serif;line-height:1.5}}
main{{max-width:1100px;margin:0 auto;padding:32px 20px 60px}} a{{color:#a78bfa}}
h1{{font-size:34px;margin:8px 0}} h2{{margin-top:36px}} .muted{{color:#8b95a7}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin:22px 0}}
.kpi{{background:#141821;border:1px solid #232a36;border-radius:16px;padding:16px 18px}} .kpi b{{display:block;font-size:30px}}
.red{{color:#f87171}} .green{{color:#34d399}}
table{{border-collapse:collapse;width:100%;margin:10px 0}} td,th{{border-bottom:1px solid #232a36;padding:8px;text-align:left}} .n{{text-align:right}}
select{{background:#141821;color:#e7ebf2;border:1px solid #232a36;border-radius:10px;padding:10px;font-size:15px;width:100%}}
.req{{background:#141821;border-left:4px solid #a78bfa;padding:12px 16px;border-radius:8px;margin:14px 0}}
.cols{{display:grid;grid-template-columns:1fr 1fr;gap:16px}} @media(max-width:800px){{.cols{{grid-template-columns:1fr}}}}
.col{{background:#141821;border:1px solid #232a36;border-radius:16px;padding:16px}}
.step{{font-family:Consolas,monospace;font-size:13px;background:#0f1218;border-radius:8px;padding:8px 10px;margin:6px 0;white-space:pre-wrap;word-break:break-word}}
.verify{{border:1px solid #f59e0b55;color:#fcd34d}} .ok{{border:1px solid #34d39955;color:#6ee7b7}}
.badge{{display:inline-block;border-radius:999px;padding:2px 10px;font-size:13px;font-weight:600}} .b-ok{{background:#064e3b;color:#6ee7b7}} .b-no{{background:#4c0519;color:#fda4af}}
pre.flow{{background:#141821;border-radius:12px;padding:14px;overflow:auto;font-size:13px}}
textarea{{width:100%;box-sizing:border-box;background:#141821;color:#e7ebf2;border:1px solid #232a36;border-radius:12px;padding:12px;font-size:15px;font-family:inherit;min-height:80px}}
button{{background:#7c3aed;color:#fff;border:0;border-radius:10px;padding:10px 18px;font-size:15px;cursor:pointer}} button:disabled{{opacity:.5}}
.chip{{background:#1c2130;color:#c4b5fd;border:1px solid #2e3650;border-radius:999px;padding:6px 12px;font-size:13px;margin:4px 6px 4px 0}}
.live{{background:#141821;border:1px solid #2e3650;border-radius:16px;padding:18px;margin:14px 0}}
</style></head><body><main>
<a href="/lab/">← Lab</a>
<h1>Sipariş Ajanı: "yaptım" deyip yapmayan ajanı yakalayan doğrulayıcı</h1>
<p class="muted">Türkçe e-ticaret müşteri işlemleri ajanı (iade, iptal, adres, kargo, stok). LangGraph ile tool calling; ajanın yaptığı işlemler önce bekletiliyor, sonuç doğrulayıcı mağaza kurallarına göre kontrol ediyor, aykırı işlemi geri alıp ajana gerekçesiyle geri bildiriyor. Yerel model: {escape(report['model'])} (Ollama).</p>
<div class="kpis">
<div class="kpi"><span class="muted">Görev başarısı</span><b><span class="red">{pct(plain['success_rate'])}</span> → <span class="green">{pct(guarded['success_rate'])}</span></b><span class="muted">düz ajan → doğrulayıcılı</span></div>
<div class="kpi"><span class="muted">Yapılmamış işlemi "yaptım" demek</span><b><span class="red">{plain['false_claims']}</span> → <span class="green">{guarded['false_claims']}</span></b><span class="muted">{report['cases']} senaryoda</span></div>
<div class="kpi"><span class="muted">Eksik işlem / kurala aykırı işlem</span><b>{plain['missed_actions']} → {guarded['missed_actions']} / {plain['wrong_actions']} → {guarded['wrong_actions']}</b><span class="muted">düz → doğrulayıcılı</span></div>
<div class="kpi"><span class="muted">Ortalama süre (RTX 4070)</span><b>{plain['avg_seconds']} → {guarded['avg_seconds']} sn</b><span class="muted">{guarded['retries']} yeniden deneme</span></div>
</div>
<h2>Canlı dene: gerçek ajana yaz</h2>
<div class="live">
<p class="muted">Yazdığınız istek bilgisayarımdaki LangGraph ajanına gidiyor (yerel {escape(report['model'])}). Her çalıştırma LangSmith'te izleniyor. Mağaza sahte: siparişler SP-1001 ile SP-1009 arası; her istekte sıfırdan başlıyor.</p>
<div id="ex"></div>
<textarea id="ask" maxlength="500" placeholder="Örn: SP-1003 nerede? Bir de SP-1004'ü iptal edin."></textarea>
<p><button id="go">Ajanı çalıştır</button> <span class="muted" id="st"></span></p>
<div id="res"></div>
</div>
<h2>Senaryoları gez</h2>
<p class="muted">Aşağıdaki kayıtlar benchmark'ın gerçek çalıştırmasından; iki ajanın hangi aracı hangi argümanla çağırdığını, doğrulayıcının neyi yakaladığını ve müşteriye giden son cevabı görebilirsiniz.</p>
<select id="pick"></select>
<div class="req" id="req"></div><div class="muted" id="exp"></div>
<div class="cols"><div class="col" id="plain"></div><div class="col" id="guarded"></div></div>
<h2>Türlere göre başarı</h2>{category_table(report)}
<h2>Akış (LangGraph)</h2>
<pre class="flow">start → agent ⇄ tools            (koşullu kenar: araç çağrısı varsa tools, yoksa verify)
verify → agent                   (koşullu kenar: kurala aykırı işlem / sahte iddia varsa geri al + geri bildirim, en fazla 2 kez)
verify → finish                  (temizse işlemleri onayla; hâlâ sorun varsa canlı desteğe devret)</pre>
<p class="muted">Kod: <a href="https://github.com/yeginbatuhan/siparis-ajani">github.com/yeginbatuhan/siparis-ajani</a> · Batuhan Yegin – AI Developer</p>
</main><script>
const rows={data};
const pick=document.getElementById('pick');
rows.forEach((r,i)=>{{const o=document.createElement('option');o.value=i;o.textContent=r.id+' · '+r.category+' · '+r.request.slice(0,70);pick.appendChild(o);}});
const esc=s=>String(s??'').replace(/[&<>]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;'}}[c]));
function side(title,s){{
 let h='<h3>'+title+' <span class="badge '+(s.success?'b-ok">doğru':'b-no">hatalı')+'</span></h3>';
 s.trace.forEach(t=>{{
  if(t.type==='tool')h+='<div class="step">🔧 '+esc(t.name)+'('+esc(JSON.stringify(t.args))+')\\n→ '+esc(JSON.stringify(t.result))+'</div>';
  else if(t.type==='verify')h+='<div class="step '+(t.problems.length?'verify">⚠ Doğrulayıcı:\\n- '+t.problems.map(esc).join('\\n- '):'ok">✓ Doğrulayıcı: sorun yok')+'</div>';
  else if(t.type==='say')h+='<div class="step">💬 '+esc(t.text)+'</div>';
 }});
 h+='<p><b>Onaylanan işlemler:</b> '+(s.actions.length?s.actions.map(a=>esc(a.tool+' '+JSON.stringify(a.args))).join('<br>'):'yok')+'</p>';
 h+='<p><b>Müşteriye son cevap:</b><br>'+esc(s.reply)+'</p>';
 if(s.wrong_actions.length)h+='<p class="red">Yanlış işlem: '+esc(JSON.stringify(s.wrong_actions))+'</p>';
 if(s.missed_actions.length)h+='<p class="red">Eksik işlem: '+esc(JSON.stringify(s.missed_actions))+'</p>';
 if(s.false_claims.length)h+='<p class="red">'+s.false_claims.map(esc).join('<br>')+'</p>';
 return h+'<p class="muted">'+s.tool_calls+' araç çağrısı · '+s.seconds+' sn</p>';
}}
function show(i){{const r=rows[i];document.getElementById('req').textContent='Müşteri: '+r.request;
 document.getElementById('exp').textContent='Beklenen işlemler: '+(r.expected.length?r.expected.map(e=>e.join(' ')).join(', '):'işlem yok, açıklama');
 document.getElementById('plain').innerHTML=side('Düz tool-calling ajan',r.plain);
 document.getElementById('guarded').innerHTML=side('Ajan + sonuç doğrulayıcı',r.guarded);}}
const API=location.hostname.endsWith('unickai.com')?'/lab/siparis-ajani/api':'https://unickai.com/lab/siparis-ajani/api';
const EX=['SP-1003 kargom nerede?','SP-1004 siparişimi iptal edin.','SP-1001 teslim aldım, kulaklığı iade etmek istiyorum.','SP-1005 kazağı iade edebilir miyim?','Termos stokta var mı?','SP-1002 monitörü iade etmek istiyorum.'];
EX.forEach(t=>{{const b=document.createElement('button');b.className='chip';b.textContent=t;b.onclick=()=>{{document.getElementById('ask').value=t;}};document.getElementById('ex').appendChild(b);}});
function liveView(s){{
 let h='';
 s.trace.forEach(t=>{{
  if(t.type==='tool')h+='<div class="step">🔧 '+esc(t.name)+'('+esc(JSON.stringify(t.args))+')\\n→ '+esc(JSON.stringify(t.result))+'</div>';
  else if(t.type==='verify')h+='<div class="step '+(t.problems.length?'verify">⚠ Doğrulayıcı:\\n- '+t.problems.map(esc).join('\\n- '):'ok">✓ Doğrulayıcı: sorun yok')+'</div>';
  else if(t.type==='say')h+='<div class="step">💬 '+esc(t.text)+'</div>';
 }});
 h+='<p><b>Onaylanan işlemler:</b> '+(s.actions.length?s.actions.map(a=>esc(a.tool+' '+JSON.stringify(a.args))).join('<br>'):'yok')+'</p>';
 h+='<p><b>Müşteriye cevap:</b><br>'+esc(s.reply)+'</p>';
 return h+'<p class="muted">'+s.tool_calls+' araç çağrısı · '+s.retries+' yeniden deneme · '+s.seconds+' sn</p>';
}}
document.getElementById('go').onclick=async()=>{{
 const q=document.getElementById('ask').value.trim();if(q.length<3)return;
 const btn=document.getElementById('go'),st=document.getElementById('st');btn.disabled=true;st.textContent='ajan çalışıyor…';document.getElementById('res').innerHTML='';
 try{{const r=await fetch(API+'/run',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{request:q}})}});
  const d=await r.json();if(!r.ok)throw new Error(d.detail||r.status);
  document.getElementById('res').innerHTML=liveView(d);st.textContent='';}}
 catch(e){{st.textContent='Ajan şu an cevap vermiyor ('+e.message+'). Birazdan tekrar deneyin.';}}
 btn.disabled=false;
}};
pick.onchange=()=>show(pick.value);
const first=rows.findIndex(r=>r.plain.success!==r.guarded.success);pick.value=first<0?0:first;show(pick.value);
</script></body></html>"""
    PAGE.parent.mkdir(exist_ok=True)
    PAGE.write_text(html, encoding="utf-8")


def write_card(report: dict) -> None:
    plain, guarded = report["plain"], report["guarded"]
    rows = "".join(f"<div class='r'><span>{CATEGORY_TR[category]} ({values['n']})</span><b><i>{pct(values['plain'])}</i> → {pct(values['guarded'])}</b></div>"
                   for category, values in report["by_category"].items())
    html = f"""<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><style>
body{{margin:0;background:#0b0d12;color:#e7ebf2;font-family:"Segoe UI",system-ui,sans-serif}}
.c{{width:1200px;height:1400px;box-sizing:border-box;padding:66px 70px;display:flex;flex-direction:column}}
.k{{color:#a78bfa;font-size:25px;font-weight:600;letter-spacing:.06em;text-transform:uppercase}}
h1{{font-size:66px;line-height:1.06;margin:16px 0 14px;letter-spacing:-.02em}} h1 b{{color:#a78bfa}}
.s{{font-size:28px;color:#9aa4b6;margin:0 0 34px;line-height:1.4}}
.duo{{display:flex;gap:22px;margin-bottom:26px}} .duo .box{{flex:1}}
.box{{background:#141821;border:1px solid #232a36;border-radius:22px;padding:26px 28px}}
.lab{{font-size:22px;color:#8b95a7;margin-bottom:10px}}
.num{{font-size:62px;font-weight:800;line-height:1}} .red{{color:#f87171}} .green{{color:#34d399}}
.sub{{font-size:22px;color:#8b95a7;margin-top:8px}}
.flow{{font-size:24px;line-height:1.5;color:#c9d1dc}} .flow b{{color:#a78bfa}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:8px 40px;font-size:24px;margin-top:6px}}
.r{{display:flex;justify-content:space-between;border-bottom:1px solid #232a36;padding:8px 0}} .r b{{color:#34d399}} .r i{{color:#8b95a7;font-style:normal}}
.f{{margin-top:auto;display:flex;justify-content:space-between;font-size:25px;color:#8b95a7}} .f b{{color:#e7ebf2}}
</style></head><body><div class="c">
<div class="k" lang="en">LangGraph · tool calling · LangSmith · {escape(report['model'])} (yerel)</div>
<h1>Müşteri işlemleri ajanı:<br>"iadenizi başlattım" deyip<br><b>aracı hiç çağırmayan</b> ajanı yakalamak</h1>
<p class="s">İade, iptal, adres, kargo ve stok araçları. Ajanın işlemleri bekletiliyor, sonuç doğrulayıcı mağaza kurallarına göre kontrol ediyor; aykırıysa geri alıp ajana gerekçesiyle geri bildiriyor.</p>
<div class="duo">
<div class="box"><div class="lab">Görev başarısı ({report['cases']} Türkçe senaryo)</div><div class="num"><span class="red">{pct(plain['success_rate'])}</span> → <span class="green">{pct(guarded['success_rate'])}</span></div><div class="sub">düz ajan → doğrulayıcılı ajan</div></div>
<div class="box"><div class="lab">Yapılmamış işlemi "yaptım" demek</div><div class="num"><span class="red">{plain['false_claims']}</span> → <span class="green">{guarded['false_claims']}</span></div><div class="sub">eksik işlem {plain['missed_actions']} → {guarded['missed_actions']} · kurala aykırı işlem {plain['wrong_actions']} → {guarded['wrong_actions']}</div></div>
</div>
<div class="box" style="margin-bottom:26px"><div class="lab">Senaryo türüne göre başarı (düz → doğrulayıcılı)</div><div class="grid">{rows}</div></div>
<div class="box"><div class="flow">Müşteri mesajı → <b>agent ⇄ tools</b> (sipariş, kargo, stok, iade, iptal, adres)<br>→ <b>verify</b>: kural ihlali ya da "yaptım" denip yapılmayan işlem var mı? → geri al + yeniden dene → onayla</div></div>
<div class="f"><span>Senaryoları gez: <b>unickai.com/lab/siparis-ajani</b></span><span>Batuhan Yegin – AI Developer</span></div>
</div></body></html>"""
    CARD.write_text(html, encoding="utf-8")


def write_all() -> None:
    report = load()
    write_page(report)
    write_readme(report)
    write_card(report)
    print("README.md, docs/index.html, docs/card.html updated")
