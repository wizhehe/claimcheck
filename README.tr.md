# claimcheck

[English](README.md) | **Türkçe**

**AI kodlama ajanlarının "yaptım / düzelttim" iddialarını gerçek tarayıcı kanıtıyla doğrulayan bağımsız çalışma zamanı hakemi.**

AI kodlama ajanları sık sık *"Mobil taşmayı düzelttim ve ödeme butonunu ekledim!"* der — oysa buton 375px ekranda dışarı taşmıştır ya da yakalanmamış bir `TypeError` sayfayı bozmuştur.

`claimcheck`, başka bir LLM'e diff üzerinden tahmin yaptırmaz. Uygulamayı gerçekten headless Chromium'da (masaüstü `1280x800` + mobil `375x812`) açar; yatay taşmaları, konsol/sayfa hatalarını, başarısız ağ isteklerini ve beklenen arayüz öğelerini kontrol edip isteğe bağlı ekran görüntüleriyle net bir **PASS / FAIL** kararı verir.

## Hızlı Başlangıç

```bash
pip install -e ".[browser]"
playwright install chromium

claimcheck http://localhost:3000 \
  --claim "Mobil başlık düzeltildi ve Fiyatlandırma CTA eklendi" \
  --expect-text "Pricing" \
  --expect-selector "a.cta" \
  --screenshots-dir ./evidence
```

`PASS` durumunda çıkış kodu `0`, `FAIL` durumunda `2` döner — Claude Code hook'ları ve CI kapıları için hazırdır.

## Lisans

MIT
