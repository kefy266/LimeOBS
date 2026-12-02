# LimeOBS asistan aracı sunucusu

Uygulamadaki yapay zekâ asistanı Groq'a doğrudan bağlanmaz; istekler bu Cloudflare Worker'a gelir ve Worker
Groq'a senin anahtarınla iletir. Anahtar uygulamanın içinde olmadığı için kimse onu çıkaramaz.

Worker şunları sabitler: model (`openai/gpt-oss-120b`), en fazla 2048 token cevap, en fazla 14 mesaj ve
IP başına dakikada 6 soru. Ek güvence olarak Groq konsolundan aylık harcama sınırı koy
(console.groq.com → Settings → Billing → Spend limit).

## Kurulum (bir kez)

```bash
cd proxy
npx wrangler login                    # tarayıcıda Cloudflare hesabınla giriş
npx wrangler secret put GROQ_API_KEY  # Groq anahtarını sorar; yazdığın ekranda görünmez
npx wrangler deploy                   # https://limeobs-ai.<hesap>.workers.dev adresini verir
```

Yayındaki adres: https://lime.kaganefe.com (`akbim_frontend/ai_assistant.py` → `AI_PROXY_URL`).
workers.dev adresi bazı Güvenli İnternet profillerinde engelli olduğu için kendi alan adı kullanılıyor.

Test: `curl https://limeobs-ai.<hesap>.workers.dev/health` → `ok`

QR eşleştirmesi `/v1/pair/<kimlik>` üzerinden tek kullanımlık şifreli giriş verisini taşır.
`/v1/device/<kimlik>` ise yalnızca rastgele cihaz anahtarını bilen telefon ve bilgisayar arasında
oturum kapatma bayrağını iletir; OBS kimlik bilgileri bu kanala gönderilmez.

## Tanıtım sitesi

Aynı Worker `website/` klasörünü de sunar: https://lime.kaganefe.com → site, `/v1/chat` ve `/health` → asistan.
Site değişince yeniden yayınla:

```bash
cd proxy && npx wrangler deploy
```

`website/.assetsignore` içindekiler (eski `downloads/` klasörü) yüklenmez.
