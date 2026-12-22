# Nexus

Türkçe kişisel asistan için kişilik dosyası, seçilmiş tercihler ve GitHub üzerinden yönetilen kısa hafıza kayıtları. **Özel kullanım** · Bu depoyu herkese açmayın. Hassas veri kaydetmeyin.

## Başlarken

| İhtiyaç | Dosya |
| --- | --- |
| ChatGPT projesinde kullanmak | [Kopyalanabilir proje talimatı](CHATGPT.md) |
| Kişiliğin tamamını incelemek | [NEXUS.md](NEXUS.md) |
| Kalıcı kayıtları görmek | [Hafıza dizini](memory/README.md) |
| Neyin kaydedilebileceğini anlamak | [Gizlilik ve onay](RULES.md) |
| Tercih testini incelemek | [80 madde](TERCIHLER.md) · [JSON](tercihler.json) |
| Depoyla çalışan asistanlar | [AGENTS.md](AGENTS.md) |
| Windows, Android ve OpenJarvis | [Uygulama kılavuzu](BASLANGIC.md) · [SOUL.md](OpenJarvis/personas/nexus/SOUL.md) |

**ChatGPT** — [CHATGPT.md](CHATGPT.md) metnini Nexus projesinde **Proje ayarları → Talimatlar** alanına ekleyin. Mevcut metni önce yedekleyin. İki kişilik metnini üst üste eklemeyin. GitHub okuma erişiminiz varsa depoyu adıyla belirtin. Yazma işlemleri için yetkili Codex veya aşağıdaki istemci gerekir. Normal bir sohbet bu dosyaları otomatik olarak yüklemeyebilir.

**Örnek istekler**

- “Nexus’u aç. Tugra-okuyucu/Nexus deposundan profilimi oku. Nerede kalmıştık?”
- “GitHub hafızamda MEMORY bölümüne okuma anahtarıyla şu tercihi kaydet. Özetin sonunda kaynak listesi göster.”
- “GitHub hafızamda MEMORY bölümündeki okuma kaydını düzelt. Kaynakları ilgili paragrafın sonunda göster.”
- “GitHub hafızamda MEMORY bölümündeki okuma kaydını unut.”

Bu cümleler örnektir. Kayıt eklenmiş sayılmaz. Unutma güncel dosyadan kaldırır. Geçmiş commitler ve kopyalar kalabilir.

## Windows üzerinden kullanım

[Depoyu ZIP olarak indir](https://github.com/Tugra-okuyucu/Nexus/archive/refs/heads/main.zip) ve çıkar veya Git ile klonla. Özel depoya erişmek için kendi GitHub hesabını kullan. Python 3.10 veya üstü yeterli. Ek Python paketi gerekmez.

```powershell
python nexus.py check
python -m unittest -v test_nexus
```

Bu iki komut yerel kopyayı ve örnek verileri sınar. GitHub'a istek göndermez. Rutinler için Node.js varsa `node Rutinler/test.js` çalıştırılabilir. Rutin listesi boştur.

### Güncel GitHub hafızası

Bağlı bir yazma aracı kullanıyorsan ayrıca erişim anahtarı oluşturman gerekmez. Standart Python istemcisi ChatGPT oturumuna erişmez. Sırayla işlem ortamındaki `NEXUS_GITHUB_TOKEN` değerini, varsa GitHub CLI oturumunu, son olarak yerel terminalde gizli girişi kullanır. Anahtarı asla sohbete, kaynak koda veya komut satırına yazma. Gerekirse yalnız bu depoya kısıtlı, süreli bir erişim anahtarı seç. Okuma için Contents read, güncelleme için Contents read and write gerekir.

```powershell
python nexus.py show PREFERENCES
python nexus.py add MEMORY okuma
python nexus.py edit MEMORY okuma
python nexus.py forget MEMORY okuma
```

Son üç satır ayrı örneklerdir. İstemci önce uzak dosyayı okur. Metni terminalde girersin. Önizlemeye **EVET** yazmadıkça değişiklik gönderilmez. İstemci depo kimliğini ve gizliliğini denetler, son okunan dosya sürümüyle değişiklik yapar ve uzaktaki sonucu doğrular. Çakışma olursa kaydı yeniden incele. Yerel kopya değişmez. Güncel bilgi için `show` kullan.

## Neler etkin?

Kişilik, 25 araç tercihi, 14 mod ve hassas olmayan başlangıç kayıtları sürümlenmiştir. GitHub, onaylı kısa kayıtlar için ortak kaynaktır. Tasarım tercihi hiçbir entegrasyona yetki vermez. Sürekli dinleme, sohbetlerin otomatik kaydı, cihaz eşitlemesi, zamanlama ve bağımsız Windows veya Android uygulaması etkin değildir. Hassas veriler için yerel kasa bu deponun kapsamı dışındadır.

Kayıt filtresi bazı şüpheli metinleri reddeder. İçeriğin hassas olmadığını kendin de kontrol et. GitHub gizlilik durumu değiştirilebildiği için hafıza kullanımından önce görünürlüğü denetle. [GitHub Contents API](https://docs.github.com/en/rest/repos/contents) · [Kaynak projeler](NEXUS.md#tasarım-kaynakları)
