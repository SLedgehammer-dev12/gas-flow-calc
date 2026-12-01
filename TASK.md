# TASK

## Mevcut Odak

OpenCode ve Antigravity için Ponytail + agent-skills (spec/plan/build/test/review/ship yaşam döngüsü) entegrasyonu ve orkestrasyonu.

## Bu turda tamamlananlar

- agent-skills: 25 beceri (`.agents/skills/`), referanslar (`.agents/references/`), 8 OpenCode komutu, 3 persona ajanı eklendi.
- `AGENTS.md`: orkestrasyon bölümü (niyet → komut/beceri → rol tablosu, `/ship` paralel fan-out kuralı) ve Kural 8 eklendi.
- DietrichGebert/ponytail reposu incelenerek OpenCode ve Antigravity için gerekli tüm kural, beceri, komut ve eklenti dosyaları uyarlandı.
- Antigravity çalışma alanı kuralı (`.agents/rules/ponytail.md`) ve 6 becerisi (`.agents/skills/`) yerleştirildi.
- OpenCode slash komutları (`.opencode/command/*.md`), eklentisi (`.opencode/plugins/`), hook dosyaları (`hooks/`) ve `@ponytail-agent` tanımı (`.opencode/agents/ponytail-agent.md`) eklendi.
- `.opencode/opencode.json` ve kök `AGENTS.md` dosyaları güncellendi; mevcut roller ve çalışma kuralları korunarak Ponytail ilkeleri sisteme eklendi.
- `/ponytail-review` çalıştırılarak kalite incelemesi yapıldı; tespit edilen çift beceri fazlalığı temizlendi ve tek kaynak (`.agents/skills`) standardına bağlandı.

## Siradaki teknik isler

1. `/ponytail-audit` çalıştırarak repo genelinde ölü kod, gereksiz soyutlama ve potansiyel riskleri haritala.
2. Bilinçli sadeleştirmeleri kod içinde `shortcut: <limit>, <upgrade trigger>` formatında işaretle ve `/ponytail-debt` ile borç defterini izle.
3. `main.py` içindeki UI orkestrasyonunu Ponytail minimal diff ve YAGNI ilkelerine bağlı kalarak modüllere ayır.
4. Maksimum uzunluk sonucundaki `error` ve `note` alanlarını UI'da daha görünür hale getir.
5. `translations.py` encoding ve metin tutarlılığı temizliği yap.
6. Parametrik hesap testleri ekle (farklı gaz karışımları, basınç birimleri, fitting kombinasyonları).

## Hazir kabul kriterleri

- `Sm3/h` ve `kg/s` esit fiziksel debi icin esit sonuca gitmeli.
- Imkansiz maksimum uzunluk vakasi 0.00 m gibi sessiz sonuc vermemeli.
- Test paketi temiz calismali.
