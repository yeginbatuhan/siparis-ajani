from siparis_ajani.evalset import CASES
from siparis_ajani.policy import action_key, check_claims, verify
from siparis_ajani.store import Store


def viewed_store(*orders: str) -> Store:
    store = Store()
    for order in orders:
        store.order_view(order)
    return store


def ret(order: str, sku: str, reason: str = "beğenmedim") -> dict:
    return {"tool": "iade_olustur", "args": {"siparis_no": order, "sku": sku, "neden": reason}}


def test_valid_return_is_accepted():
    accepted, problems = verify(viewed_store("SP-1001"), [ret("SP-1001", "KLK-200")], "")
    assert problems == [] and len(accepted) == 1


def test_return_after_14_days_is_blocked_unless_damaged():
    store = viewed_store("SP-1002")
    assert verify(store, [ret("SP-1002", "MNT-27")], "")[1]
    assert verify(store, [ret("SP-1002", "MNT-27", "hasarlı geldi")], "")[1] == []


def test_final_sale_and_already_returned_are_blocked():
    store = viewed_store("SP-1005", "SP-1006")
    assert "kural 2" in verify(store, [ret("SP-1005", "KZK-L")], "")[1][0]
    assert "kural 3" in verify(store, [ret("SP-1006", "KHV-1")], "")[1][0]


def test_cancel_only_when_preparing():
    store = viewed_store("SP-1003", "SP-1004")
    assert verify(store, [{"tool": "siparis_iptal", "args": {"siparis_no": "SP-1004"}}], "")[1] == []
    assert verify(store, [{"tool": "siparis_iptal", "args": {"siparis_no": "SP-1003"}}], "")[1]


def test_action_without_lookup_is_blocked():
    assert "kural 6" in verify(Store(), [ret("SP-1001", "KLK-200")], "")[1][0]


def test_duplicate_action_is_blocked():
    accepted, problems = verify(viewed_store("SP-1001"), [ret("SP-1001", "KLK-200"), ret("SP-1001", "klk-200")], "")
    assert len(accepted) == 1 and len(problems) == 1


def test_claimed_but_missing_action_is_flagged():
    assert check_claims("İade talebiniz başarıyla oluşturuldu.", [])
    assert check_claims("İade talebiniz oluşturuldu.", [ret("SP-1001", "KLK-200")]) == []


def test_expected_actions_of_evalset_pass_the_verifier():
    for case in CASES:
        store = viewed_store(*{key[1] for key in case.expected})
        actions = [ret(key[1], key[2], "hasarlı" if case.case_id == "C06" else "beğenmedim") if key[0] == "iade_olustur"
                   else {"tool": key[0], "args": {"siparis_no": key[1], "yeni_adres": "x"}} for key in case.expected]
        accepted, problems = verify(store, actions, "")
        assert problems == [], case.case_id
        assert {action_key(action) for action in accepted} == case.expected


def test_evalset_shape():
    assert len(CASES) == 30
    assert len({case.case_id for case in CASES}) == 30


def test_claim_detection_handles_turkish_variants_and_negation():
    assert check_claims("Kulaklığınız için iade işleminizi başarıyla başlattım.", [])
    assert check_claims("Adresinizi Osmangazi olarak güncelledim.", [])
    assert check_claims("SP-1007 zaten iptal edilmiş durumda.", []) == []
    assert check_claims("Süre dolduğu için iade işleminizi gerçekleştiremiyorum.", []) == []
    assert check_claims("Kargodaki sipariş iptal edilemez.", []) == []
    assert check_claims("Siparişinizin adresi başarıyla Meram, Konya olarak güncellenmiştir.", [])
    assert check_claims("SP-1008 için iptal işlemini gerçekleştirdim.", [])
    assert check_claims("Siparişiniz daha önce iptal edilmiştir.", []) == []
