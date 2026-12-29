# Uçuş Hakkım

**Prompt Engineering dersi dönem projesi**<br>
Arda Aydın, 1306230121<br>
İstanbul Üniversitesi-Cerrahpaşa, Aralık 2026

**Proje raporu:** [report/rapor.pdf](report/rapor.pdf)

Uçuşu geciken, iptal edilen ya da uçağa alınmayan yolcu başına geleni kendi cümleleriyle yazıyor. Uygulama havayolunun kaç avro ödemesi gerektiğini ve nedenini söylüyor, istenirse dilekçeyi de yazıyor.

<img src="report/figures/app.jpg" width="49%" alt="Yolcunun hikâyesi ve havayolunun ödemesi gereken tutar"> <img src="report/figures/petition.jpg" width="49%" alt="Aynı hikâyenin dilekçesi ve soru kutusu">

## Nasıl çalışıyor?

```
hikâye ──▶ 1 Anla ─────▶ 2 Hesapla ─────▶ 3 Anlat ─────▶ tutar, neden, dilekçe
           dil modeli    Python kodu      dil modeli
```

1. **Anla.** Model hikâyeyi okuyup dokuz bilgiyi JSON olarak çıkarıyor. Bunların arasında olayın türü, kalkış ve varış şehri, gecikme ve sebep var. Model süreleri sayıya çevirmiyor, yolcunun yazdığını aynen kopyalıyor, örneğin "3 saat 50dk". Kopyaladığı sözü [app/reading.py](app/reading.py) sayıya çeviriyor, hikâyede geçmeyen şehri ve süreyi de siliyor. Yolcunun yazmadığı bilgi `null` kalıyor.
2. **Hesapla.** [app/rules.py](app/rules.py) dosyasındaki `hak_hesapla` fonksiyonu yolcu hakları yönetmeliğini ([SHY-YOLCU](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=15549&MevzuatTur=7&MevzuatTertip=5)) uyguluyor. Bu adımda model yok, çünkü dil modeli mesafe, saat farkı ve yasal sınırlarla güvenilir hesap yapamıyor. Gereken bir bilgi eksikse uygulama tahmin yürütmüyor, yolcuya tek bir soru soruyor.
3. **Anlat.** Model sonucu sade bir dille anlatıyor ve hikâyeyi dilekçe diline çeviriyor. Tutarı ve madde numaralarını kod ekliyor. Modelin metninde ona verilmemiş bir sayı varsa kod metni geri çeviriyor.

Sayfadaki ikinci kutu "Oteli kim öder?" gibi serbest soruları RAG ile cevaplıyor. İlk prompt 20 maddeden üçünü seçiyor, ikinci prompt yalnız o maddelere bakarak cevap veriyor ve dayandığı maddeyi gösteriyor. Cevap yönetmelikte yoksa uygulamanın bunu söylemesi gerekiyor. Uçuşla ilgisi olmayan 8 sorunun hepsinde, uçuşla ilgili olup yönetmelikte bulunmayan 14 sorunun 10'unda söyledi. Kalan 4 soruda en yakın kuralı anlattı.

## Kullanılan teknikler

| Teknik | Nerede? |
|---|---|
| Role prompting, few-shot | Beş promptun hepsinde |
| Structured output | Hikâyeyi okurken ve soru kutusunun iki adımında |
| Prompt chaining, tool calling | Anla → `hak_hesapla` → Anlat |
| RAG | Soru kutusunda |
| Çıktı denetimi ve prompt injection önlemi | Hikâyede, açıklamada ve dilekçede |

## Testler ve sonuçlar

Promptu 120 yolcu hikâyesiyle ölçtüm. 40 hikâyeyi promptu geliştirmek, 40'ını validation, son 40'ını da test için ayırdım. Hikâyelerin yarısı telefonda aceleyle yazılmış gibi, noktalaması ve Türkçe harfleri eksik, yazım hataları var. Test hikâyelerini prompt bittikten sonra yalnız bir kez çalıştırdım.

![80 geliştirme ve validation hikâyesinde prompt sürümlerinin sonuçları](report/figures/versions.png)

| | Geliştirme | Validation | Test |
|---|---|---|---|
| İlk prompt | 1/40 | 0/40 | |
| Son prompt | 40/40 | 37/40 | 32/40 |

Testteki 8 yanlışın 2'sinde tutar yanlış, 6'sında ise uygulama gereksiz bir soru soruyor. Her sürümde neyin değiştiği [prompts/README.md](prompts/README.md) sayfasında, bütün ölçümler [results/README.md](results/README.md) sayfasında. Orada yazım hatalarının etkisi, saldırılar, dokuz modelin karşılaştırması ve promptun İngilizce sürümü de var.

## Çalıştırma

1. [LM Studio](https://lmstudio.ai)'yu kurun, `gemma-4-e2b-it` modelini indirin ve Developer sekmesinden sunucuyu başlatın.
2. Ardından şu komutları çalıştırın:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m app.server
```

Uygulama http://localhost:5002 adresinde açılıyor. Model bilgisayarınızda çalışıyor ve yazdıklarınız internete gönderilmiyor.

OpenAI sohbet formatını kullanan başka bir sunucu da olur. Bunun için `LLM_URL`, `LLM_MODEL` ve gerekirse `LLM_KEY` ortam değişkenlerini verin.

## Testleri çalıştırma

```bash
python -m pytest                                       # modelin çevresindeki kod, model gerekmez
python -m tests.evaluate understand --set dogrulama    # son prompt, 40 validation hikâyesi
python -m tests.evaluate_rag                           # soru kutusu
python -m tests.experiments typing                     # yazım hataları
python -m tests.experiments attacks                    # prompt injection
```

## Klasörler

| | |
|---|---|
| [app](app) | Prompt zinciri, modeli denetleyen kod, hesap aracı ve web sayfası |
| [prompts](prompts) | Beş prompt ve ana promptun eski sürümleri |
| [data](data) | Yönetmelik, kuralların sade dille yazılmış hâli ve havalimanı konumları |
| [tests](tests) | 120 hikâye, 62 soru, 16 saldırı ve bunları puanlayan kod |
| [results](results) | Bütün cevaplar ve ölçümlerin özeti |
| [report](report) | Proje raporu |

Uygulama bilgi amaçlıdır, hukuki danışmanlık yerine geçmez. Havalimanı konumları [OurAirports](https://ourairports.com/data/) verisinden alındı (kamu malı).
