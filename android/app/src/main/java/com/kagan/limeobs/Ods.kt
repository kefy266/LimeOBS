package com.kagan.limeobs

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import okhttp3.Cookie
import okhttp3.CookieJar
import okhttp3.FormBody
import okhttp3.HttpUrl
import okhttp3.HttpUrl.Companion.toHttpUrl
import okhttp3.OkHttpClient
import okhttp3.Request
import org.json.JSONArray
import org.json.JSONObject
import java.io.IOException
import java.util.concurrent.TimeUnit

/**
 * Akbim ODS (Online Değerlendirme Sistemi): yayınevi/kurum denemelerinin sonuçları (ör. okul.ozdebir.net).
 * Akbim OBS'ten ayrı bir üründür; şifre yoktur, il → kurum → sınıf seviyesi → öğrenci no / T.C. ile girilir.
 * Masaüstündeki limeobs_qt/ods.py'nin eşi. Bağlantı bilgileri Kasa'da (Android Keystore) şifreli durur.
 */
class OdsBaglanti(private val kasa: Kasa) {
    data class Secenek(val deger: String, val ad: String)
    data class Bilgi(val adres: String, val il: String, val kurum: String, val kurumAd: String, val seviye: String, val numara: String)
    class OdsHatasi(mesaj: String) : IOException(mesaj)

    private val cerezler = mutableMapOf<String, List<Cookie>>()
    private val http = OkHttpClient.Builder()
        .cookieJar(object : CookieJar {
            override fun saveFromResponse(url: HttpUrl, cookies: List<Cookie>) {
                synchronized(cerezler) { cerezler[url.host] = (cerezler[url.host].orEmpty().filter { c -> cookies.none { it.name == c.name } } + cookies) }
            }
            override fun loadForRequest(url: HttpUrl) = synchronized(cerezler) { cerezler[url.host].orEmpty() }
        })
        .followRedirects(false)
        .connectTimeout(10, TimeUnit.SECONDS)
        .readTimeout(20, TimeUnit.SECONDS)
        .build()
    private val kilit = Mutex()
    private var girisli = false
    private val sonuclar = mutableMapOf<String, SinavDetayi>()

    val bilgi: Bilgi?
        get() = runCatching {
            val o = JSONObject(kasa.odsOku() ?: return null)
            Bilgi(o.getString("adres"), o.getString("il"), o.getString("kurum"), o.optString("kurumAd"), o.getString("seviye"), o.getString("numara"))
        }.getOrNull()

    val bagli get() = bilgi != null

    /** OBS hesabı olmadan, giriş ekranından yalnızca ODS ile girildi mi (uygulama yalnız ODS sınavlarını gösterir). */
    val bagimsiz: Boolean
        get() = runCatching { JSONObject(kasa.odsOku() ?: return false).optBoolean("bagimsiz") }.getOrDefault(false)

    /** OBS girişi yapılınca ODS bu hesaba bağlanır: bağımsız işareti kalkar. */
    fun bagimsiziBirak() {
        val o = runCatching { JSONObject(kasa.odsOku() ?: return) }.getOrNull() ?: return
        kasa.odsYaz(o.put("bagimsiz", false).toString())
    }

    // ---------------------------------------------------------------- herkese açık uçlar

    suspend fun iller(adres: String): List<Secenek> = withContext(Dispatchers.IO) {
        val a = JSONArray(getir("${temizAdres(adres)}/backend/city"))
        (0 until a.length()).mapNotNull { a.optJSONObject(it) }
            .mapNotNull { o -> o.optString("Plaka").takeIf { it.isNotBlank() }?.let { Secenek(it, o.optString("Ad").trim()) } }
    }

    suspend fun kurumlar(adres: String, il: String): List<Secenek> = withContext(Dispatchers.IO) {
        val url = "${temizAdres(adres)}/backend/city".toHttpUrl().newBuilder()
            .addQueryParameter("action", "loadKurum").addQueryParameter("City", il).build()
        val a = JSONArray(getir(url.toString()))
        (0 until a.length()).mapNotNull { a.optJSONObject(it) }
            .mapNotNull { o -> o.optString("KurumKod").takeIf { it.isNotBlank() }?.let { Secenek(it, o.optString("KurumAd").split(Regex("\\s+")).filter(String::isNotBlank).joinToString(" ")) } }
    }

    // ---------------------------------------------------------------- giriş

    private fun girisYap(b: Bilgi) {
        val govde = FormBody.Builder().add("logintype", "5").add("city", b.il).add("kurum", b.kurum)
            .add("classLevel", b.seviye).add("tcno", b.numara).build()
        val metin = http.newCall(Request.Builder().url("${b.adres}/backend/login.php").post(govde).build()).execute().use {
            if (!it.isSuccessful) throw IOException("ODS sunucusu yanıt vermedi (${it.code}).")
            it.body?.string().orEmpty()
        }
        val o = runCatching { JSONObject(metin) }.getOrNull() ?: throw OdsHatasi("ODS sunucusu beklenmeyen bir yanıt verdi.")
        if (!o.optBoolean("success"))
            throw OdsHatasi(o.optString("error").ifBlank { o.optString("msg") }.ifBlank { "Bilgiler eşleşmedi. İl, kurum, seviye ve numarayı kontrol et." })
        girisli = true
    }

    suspend fun bagla(adres: String, il: String, kurum: String, kurumAd: String, seviye: String, numara: String, bagimsiz: Boolean = false) = withContext(Dispatchers.IO) {
        kilit.withLock {
            val b = Bilgi(temizAdres(adres), il, kurum, kurumAd, seviye, numara.trim())
            if (b.il.isBlank() || b.kurum.isBlank() || b.seviye.isBlank() || b.numara.isBlank()) throw OdsHatasi("İl, kurum, sınıf seviyesi ve numara gerekli.")
            synchronized(cerezler) { cerezler.clear() }
            girisli = false
            girisYap(b)
            kasa.odsYaz(JSONObject().put("adres", b.adres).put("il", b.il).put("kurum", b.kurum).put("kurumAd", b.kurumAd)
                .put("seviye", b.seviye).put("numara", b.numara).put("bagimsiz", bagimsiz).toString())
            sonuclar.clear()
        }
    }

    fun kaldir() {
        kasa.odsSil()
        synchronized(cerezler) { cerezler.clear() }
        girisli = false
        sonuclar.clear()
    }

    /** webStuActions.php; oturum yoksa ya da düşmüşse (yönlendirme) bir kez yeniden girer. */
    private fun islem(b: Bilgi, parametreler: Map<String, String>): JSONObject {
        if (!girisli) girisYap(b)
        val url = "${b.adres}/student/webStuActions.php".toHttpUrl().newBuilder().apply {
            parametreler.forEach { (k, v) -> addQueryParameter(k, v) }
        }.build()
        repeat(2) { deneme ->
            val (kod, metin) = http.newCall(Request.Builder().url(url).build()).execute().use { it.code to it.body?.string().orEmpty() }
            val o = if (kod == 200) runCatching { JSONObject(metin) }.getOrNull() else null
            if (o != null && !(o.optBoolean("success", true).not() && o.optString("msg").lowercase().contains("oturum"))) return o
            if (deneme == 0) girisYap(b)
        }
        throw OdsHatasi("ODS oturumu açılamadı.")
    }

    // ---------------------------------------------------------------- veriler

    /** ODS sınavları (sonuçlarıyla), Sınavlar ekranındaki Sinav biçiminde; kategori "ODS", kimlik "ods:<id>" */
    suspend fun sinavlar(): List<Sinav> = withContext(Dispatchers.IO) {
        kilit.withLock {
            val b = bilgi ?: return@withLock emptyList()
            val idx = islem(b, mapOf("action" to "loadIndex"))
            if (!idx.optBoolean("success")) throw OdsHatasi(idx.optString("msg").ifBlank { "ODS sınav listesi alınamadı." })
            val dizi = idx.optJSONArray("examData") ?: JSONArray()
            (0 until dizi.length()).mapNotNull { dizi.optJSONObject(it) }.map { e ->
                val id = e.optString("id")
                val tarih = e.optString("Tarih").take(10).split("-").let { if (it.size == 3) "${it[2]}.${it[1]}.${it[0]}" else "" }
                val r = islem(b, mapOf("action" to "loadExamResult", "examId" to id))
                val veri = if (r.optBoolean("success")) r.optJSONObject("data") else null
                val ad = e.optString("SinavAd").trim()
                if (veri == null) {
                    Sinav(ad, tarih, "ODS", 0.0, 0.0, 0, 0, 0, 0, 0.0, "", "", kimlik = "ods:$id", yayinlandi = false)
                } else {
                    val detay = sonucCoz(veri)
                    sonuclar["ods:$id"] = detay
                    val soru = detay.dersler.sumOf { it.soru }
                    val dogru = detay.dersler.sumOf { it.dogru }
                    fun sira(ad: String) = detay.dereceler.firstOrNull { it.ad == ad }?.sira?.toString() ?: ""
                    Sinav(
                        ad, tarih, "ODS", detay.puan, Math.round(detay.dersler.sumOf { it.net } * 100) / 100.0,
                        dogru, detay.dersler.sumOf { it.yanlis }, detay.dersler.sumOf { it.bos }, soru,
                        if (soru > 0) dogru * 100.0 / soru else 0.0, sira("Kurum"), sira("Şube"), kimlik = "ods:$id",
                    )
                }
            }
        }
    }

    fun detay(kimlik: String): SinavDetayi? = sonuclar[kimlik]

    companion object {
        const val VARSAYILAN_ADRES = "okul.ozdebir.net"

        fun temizAdres(adres: String): String {
            var a = adres.trim().trimEnd('/').ifBlank { VARSAYILAN_ADRES }
            if (!a.startsWith("http://") && !a.startsWith("https://")) a = "https://$a"
            listOf("/student/login.php", "/student/main.php", "/student", "/index.php").forEach { if (a.endsWith(it)) a = a.removeSuffix(it) }
            return a
        }

        /** ODS işaretlemesi düz harftir: anahtarla aynıysa doğru, boşluksa boş, başka harfse yanlış. */
        fun cevaplar(anahtar: String, isaret: String): List<Cevap> = anahtar.mapIndexed { i, k0 ->
            val k = k0.uppercaseChar()
            val m = (isaret.getOrNull(i) ?: ' ').uppercaseChar()
            when {
                k !in 'A'..'E' -> Cevap(i + 1, "–", m.toString().trim(), 'i')
                m == ' ' || m == '-' || m == '*' -> Cevap(i + 1, k.toString(), "", 'b')
                m == k -> Cevap(i + 1, k.toString(), m.toString(), 'd')
                else -> Cevap(i + 1, k.toString(), m.toString(), 'y')
            }
        }

        fun sonucCoz(d: JSONObject): SinavDetayi {
            fun sayilar(ad: String) = d.optJSONArray(ad) ?: JSONArray()
            val ss = sayilar("ss"); val dd = sayilar("d"); val yy = sayilar("y"); val nn = sayilar("n")
            val anahtarlar = sayilar("examKey"); val isaretler = sayilar("answer")
            val dersDizi = sayilar("lessons")
            val dersler = (0 until dersDizi.length()).map { i ->
                val soru = ss.optInt(i)
                val anahtar = anahtarlar.optString(i)
                DersSonucu(
                    SinavKarnesi.dersAdi(dersDizi.optJSONObject(i)?.optString("lesson").orEmpty()), soru, dd.optInt(i), yy.optInt(i),
                    Math.round(nn.optDouble(i, 0.0) * 100) / 100.0, null,
                    if (anahtar.isNotEmpty() && anahtar.length == soru) cevaplar(anahtar, isaretler.optString(i)) else emptyList(),
                )
            }
            val toplamlar = mutableMapOf<String, Int>()
            val sayi = sayilar("sayi")
            for (i in 0 until sayi.length()) {
                val o = sayi.optJSONObject(i) ?: continue
                val ad = o.optString("label").let { if (it.lowercase().contains("genel") || it.lowercase().contains("türkiye")) "Genel" else it.trim() }
                toplamlar[ad] = o.optInt("value")
            }
            val etiketler = sayilar("dereceLabel")
            val sira = d.optJSONArray("derece")?.optJSONArray(0) ?: JSONArray()
            val dereceler = (0 until etiketler.length()).mapNotNull { i ->
                val ad = etiketler.optString(i)
                val s = sira.optInt(i)
                if (s <= 0) null else Derece(if (ad == "Genel") "Türkiye" else ad, s, toplamlar[ad] ?: 0)
            }
            val puan = d.optJSONArray("p")?.optJSONObject(0)?.optString("puan")?.replace(',', '.')?.toDoubleOrNull() ?: 0.0
            return SinavDetayi(null, toplamlar["Şube"] ?: 0, toplamlar["Kurum"] ?: 0, "", dersler, emptyList(),
                dereceler = dereceler, puan = Math.round(puan * 100) / 100.0)
        }

        private val ortakHttp = OkHttpClient.Builder().connectTimeout(10, TimeUnit.SECONDS).readTimeout(20, TimeUnit.SECONDS).build()

        private fun getir(url: String): String = ortakHttp.newCall(Request.Builder().url(url).build()).execute().use {
            if (!it.isSuccessful) throw IOException("ODS adresine ulaşılamadı (${it.code}).")
            it.body?.string().orEmpty()
        }
    }
}
