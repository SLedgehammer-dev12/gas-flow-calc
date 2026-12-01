# TODO

## Session Handoff - 2026-10-18 (agent-skills Entegrasyonu ve Orkestrasyon)

- addyosmani/agent-skills entegre edildi:
  - 25 beceri: `.agents/skills/` (Antigravity + OpenCode ortak; `opencode.json` `skills.paths` zaten kapsiyor)
  - Ortak kontrol listeleri: `.agents/references/` (beceriler `../../references/` ile bunlara bakar)
  - OpenCode komutlari: `.opencode/command/` (`spec plan build test review code-simplify ship constraints`; `webperf` web odakli oldugu icin alinmadi)
  - Persona ajanlari: `.opencode/agents/` + `opencode.json` (`code-reviewer`, `security-auditor`, `test-engineer`)
  - Orkestrasyon: `AGENTS.md` -> "Orkestrasyon (agent-skills)" bolumu + Kural 8 (TDD)
- Dogrulanmadi: OpenCode/agy CLI bu makinede yok; komut/ajan yukleme calisma zamaninda denenmedi.
- Siradaki adim:
  - OpenCode'da `/review` ve `/ship` ile gercek calisma testi; `/ship` paralel fan-out'un OpenCode'da calistigini dogrula.
  - Antigravity'de global `agent-skills` eklentisi ile workspace kopyasi cakisirsa (ayni isim) workspace oncelikli; gerekirse `.agents/skills` kopyasini sil.

## Session Handoff - 2026-10-18 (Ponytail Multi-Agent & Minimal Diff Entegrasyonu)

- DietrichGebert/ponytail reposu OpenCode ve Antigravity icin projeye entegre edildi:
  - Antigravity kuralı: `.agents/rules/ponytail.md` (otomatik kural enjeksiyonu)
  - Antigravity ve OpenCode ortak becerileri (single source of truth): `.agents/skills/` (`ponytail`, `ponytail-review`, `ponytail-audit`, `ponytail-debt`, `ponytail-gain`, `ponytail-help`)
  - OpenCode slash komutları: `.opencode/command/*.md` (`/ponytail`, `/ponytail-review`, `/ponytail-audit`, `/ponytail-debt`, `/ponytail-gain`, `/ponytail-help`)
  - OpenCode yerel eklentisi ve hook altyapısı: `.opencode/plugins/` (`index.js`, `ponytail.mjs`, `ponytail-frontmatter.cjs`, `hooks/`) ve kök `hooks/`
  - OpenCode subagent tanımı: `.opencode/agents/ponytail-agent.md` (`@ponytail-agent` çağrısı)
  - OpenCode yapılandırması: `.opencode/opencode.json` (`instructions`, `plugins`, `skills.paths`, `agent` alanları güncellendi)
  - Proje kuralı: `AGENTS.md` içerisine Rol 5 (Ponytail) ve Kurallar 6 & 7 eklendi
  - `/ponytail-review` incelemesi tamamlandı: Çift tanımlı beceri fazlalığı temizlendi ve V1 fallback yolu `.agents/skills` olarak güncellendi.
- Calisma agaci:
  - Değişenler: `.opencode/opencode.json`, `AGENTS.md`, `.opencode/plugins/ponytail.mjs`, `TODO.md`, `TASK.md`
  - Yeni dosyalar: `.agents/rules/ponytail.md`, `.agents/skills/`, `.opencode/command/`, `.opencode/agents/ponytail-agent.md`, `.opencode/plugins/`, `hooks/`
- Siradaki teknik adim:
  - Kod tabanında `/ponytail-audit` çalıştırılarak gereksiz kod/bağımlılık denetimi yapmak.
  - Varsa kestirmeleri `shortcut: <limit>, <upgrade trigger>` formatında işaretlemek ve `/ponytail-debt` ile borç defterini izlemek.

## Session Handoff - 2026-04-11

- Faz duyarlı altyapının ilk calisan versiyonu eklendi:
  - `flow_utils.py` ile `flow_mode` normalize edildi.
  - `target_utils.py` ile `calc_target_mode` normalize edildi.
  - `calculations.py` icine `detect_phase`, iki faz property split, basit Lockhart-Martinelli segment kaybi, `phase_profile`, `transition_to_two_phase_m` eklendi.
  - `controllers.py`, `reporting.py`, `main.py` faz bilgisi ve warning banner icin guncellendi.
- Test durumu:
  - `pytest -q` -> `28 passed`
- Calisma agaci:
  - degisen dosyalar: `calculations.py`, `controllers.py`, `main.py`, `reporting.py`
  - yeni dosyalar: `flow_utils.py`, `target_utils.py`
- Siradaki teknik adim:
  - `calculate_max_length()` icindeki binary-search solver'ini ayri ortak segment solver uzerine tasiyip iki faz davranisini ic iterasyon seviyesinde de tutarli hale getir.
  - Faz warning popup akisini ekle.
  - Gerekirse `phase_profile` verisini CSV/export ve sema tarafina tasiyip gorsellestir.

## High Priority

- `main.py` icindeki UI orkestrasyonunu daha kucuk modullere bol.
- `translations.py` icin encoding ve metin tutarliligi temizligi yap.
- Hesap hedefleri icin daha genis regresyon testi ekle:
  - `pressure_drop`
  - `max_length`
  - `min_diameter`
- UI tarafinda `error` ve `note` sonuc durumlarini daha belirgin goster.

## Medium Priority

- Hesap motorundaki tum birim donusumlerini ayri utility katmanina tasi.
- `main.py` rapor olusturma mantigini ayri modullere bol.
- Update/config diagnostik ekranini uygulama icine ekle.
- Fitting agirlikli maksimum uzunluk senaryolari icin yardim metni ekle.

## Low Priority

- `assets/` klasorundeki gorsellerin aktif kullanilip kullanilmadigini dogrula.
- README ve kullanici kilavuzunu daha kapsamli hale getir.
- Sonuc ekranina daha detayli fizibilite aciklamalari ekle.
