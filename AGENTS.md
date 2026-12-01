# AGENTS

## Amac

Bu dosya, projede calisacak kisi veya ajanlarin sorumluluk sinirlarini netlestirir.

## Roller

### 1. Calculation Agent

- Sahiplik:
  - `calculations.py`
  - `data.py`
  - hesap motoru testleri
- Sorumluluk:
  - birim donusumleri
  - basinç kaybi, maksimum uzunluk, minimum cap
  - fiziksel tutarlilik kontrolleri

### 2. UI Agent

- Sahiplik:
  - `main.py`
  - `ui/`
  - `translations.py`
- Sorumluluk:
  - girdi toplama
  - sonuc sunumu
  - hata ve uyari metinleri
  - kullanici akisi

### 3. QA Agent

- Sahiplik:
  - `tests/`
  - release dogrulama akisi
- Sorumluluk:
  - regresyon testleri
  - edge-case senaryolari
  - paketleme oncesi smoke test

### 4. Release Agent

- Sahiplik:
  - `RELEASE.md`
  - `CHANGELOG.md`
  - `release_metadata.py`
- Sorumluluk:
  - surum notlari
  - cikis kontrol listesi
  - exe paket dogrulamasi

### 5. Ponytail (Lazy Senior Dev Mode)

- Sahiplik:
  - `.agents/rules/ponytail.md`
  - `.agents/skills/`
  - `.opencode/command/`
  - `.opencode/plugins/`
- Sorumluluk:
  - YAGNI (You Aren't Gonna Need It): Gereksiz soyutlama, kütüphane ve kullanılmayan kod eklememe
  - En küçük çalışan çözüm (minimal working diff)
  - Standart kütüphane ve projede var olan fonksiyonları önceliklendirme
  - Bilinçli sadeleştirmeleri kod içinde `shortcut: <limit>, <upgrade trigger>` olarak etiketleme
  - Kod inceleme (`/ponytail-review`), repo denetimi (`/ponytail-audit`), borç takibi (`/ponytail-debt`)

## Calisma Kurallari

1. Hesap degisikligi test olmadan merge edilmemeli.
2. UI metni degisiyorsa `translations.py` ve ilgili ekran birlikte kontrol edilmeli.
3. Birim donusumu gorulen her yerde ortak helper tercih edilmeli.
4. `main.py` icinde yeni hesap mantigi yazmak yerine `calculations.py` genisletilmeli.
5. Release oncesi en az bir `Sm3/h` ve bir `kg/s` senaryosu manuel dogrulanmali.
6. Yeni kod yazarken veya düzenlerken Ponytail ilkelerine uyulmalı (minimal diff, YAGNI, önce stdlib).
7. Bilinçli kestirmeler mutlaka `shortcut: <limit>, <upgrade trigger>` yorumuyla işaretlenmeli.
8. Hesap motoru veya birim donusumu degisikliginde `test-driven-development` becerisi (RED -> GREEN) uygulanmali; yeni test `tests/` altina eklenmeli.

## Orkestrasyon (agent-skills)

Kaynak: https://github.com/addyosmani/agent-skills. Beceriler `.agents/skills/` (Antigravity + OpenCode ortak), ortak kontrol listeleri `.agents/references/`, OpenCode komutlari `.opencode/command/`, persona ajanlari `.opencode/agents/`. Desen katalogu: `.agents/references/orchestration-patterns.md`.

Temel kural: **Orkestrator kullanici (veya slash komut) olur; persona baska persona cagirmaz.** Orkestrasyon derinligi en fazla 1.

### Yasam dongusu (kullanici surer)

`/spec` -> `/plan` -> `/build` -> `/test` -> `/review` -> `/ship`

| Niyet | Komut / Beceri | Proje sahibi rol |
|-------|----------------|------------------|
| Yeni ozellik tanimi | `/spec` (`spec-driven-development`) | ilgili alan rolu |
| Gorev kirma | `/plan` (`planning-and-task-breakdown`) | ilgili alan rolu |
| Uygulama | `/build` (`incremental-implementation` + `test-driven-development`) | Calculation / UI Agent |
| Hata / basarisiz test | `debugging-and-error-recovery` | QA Agent |
| Test | `/test` (`test-driven-development`) | QA Agent / `@test-engineer` |
| Kod inceleme | `/review` (`code-review-and-quality`) | `@code-reviewer` |
| Sadelestirme | `/code-simplify` + `/ponytail-review` | Ponytail |
| Guvenlik (auth.py, updater.py) | `security-and-hardening` | `@security-auditor` |
| Surum cikisi | `/ship` (`shipping-and-launch`) | Release Agent |

### Kapsam ve cakisma kurallari

- `/ship`: `@code-reviewer`, `@security-auditor`, `@test-engineer` ayni anda (paralel) calistirilir, sonuclar ana oturumda birlestirilir; go/no-go + rollback plani uretilir. Release Agent release kontrol listesini (kural 5: `Sm3/h` ve `kg/s`) ayrica dogrular.
- Beceri/komut ile Ponytail ilkesi celisirse: once Ponytail (minimal diff), sonra beceri adimlari uygulanir; atlanan adim yanitta belirtilir.
- Bu proje Python/Tkinter masaustu uygulamasidir: web odakli beceriler (`frontend-ui-engineering`, `browser-testing-with-devtools`, web-performance) yalniz web ciktisi uretildiginde kullanilir.
- Antigravity'de `/build` vb. sarmalayici komutlar bazi surumlerde gorunmeyebilir; dogrudan `/agent-skills:<beceri-adi>` veya `.agents/skills` becerileri cagrilir.
- OpenCode'da beceriler `skill` araciyla yuklenir; yukaridaki niyet tablosuna uyulur.
