package com.kagan.limeobs

import android.net.Uri
import android.util.Base64
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.material.icons.automirrored.outlined.Logout
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Computer
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.ListItem
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.activity.compose.rememberLauncherForActivityResult
import com.journeyapps.barcodescanner.ScanContract
import com.journeyapps.barcodescanner.ScanOptions
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.security.SecureRandom
import java.util.concurrent.TimeUnit
import javax.crypto.Cipher
import javax.crypto.spec.GCMParameterSpec
import javax.crypto.spec.SecretKeySpec

/**
 * Telefondan QR ile bilgisayarda giriş (masaüstündeki limeobs_qt/qr_login.py'nin eşi).
 * Bilgisayarın gösterdiği QR, tek kullanımlık giriş anahtarının yanında kalıcı olmayan bir cihaz iptal kanalı taşır.
 * Telefon, kullanıcı onaylayınca okul adresini, T.C.'yi ve şifreyi bu anahtarla AES-256-GCM ile şifreleyip aracı sunucuya
 * bırakır; bilgisayar alıp çözer. Anahtar QR'dan çıkmaz (# sonrası sunucuya gitmez), sunucu yalnızca şifreli veri görür.
 */
data class BagliBilgisayar(val id: String, val secret: String, val name: String)
data class EslesmeKodu(
    val kimlik: String,
    val anahtar: ByteArray,
    val bilgisayar: BagliBilgisayar? = null,
)

object BilgisayarGirisi {
    private const val SUNUCU = "https://lime.kaganefe.com"
    private val KIMLIK = Regex("""^[A-Za-z0-9_-]{22,64}$""")
    private val ANAHTAR = Regex("""^[A-Za-z0-9_-]{43}$""")
    private val http = OkHttpClient.Builder().connectTimeout(10, TimeUnit.SECONDS).readTimeout(15, TimeUnit.SECONDS).build()
    private const val B64 = Base64.URL_SAFE or Base64.NO_PADDING or Base64.NO_WRAP
    var cihazSurumu by mutableStateOf(0)
        private set

    fun cihazListesiDegisti() {
        cihazSurumu++
    }

    /** QR geçerli bir LimeOBS giriş koduysa (kimlik, anahtar); değilse null. Yalnızca LimeOBS sunucusu kabul edilir. */
    fun coz(metin: String): EslesmeKodu? {
        val uri = runCatching { Uri.parse(metin.trim()) }.getOrNull() ?: return null
        if (uri.scheme != "https" || uri.host != "lime.kaganefe.com" || uri.path?.trimEnd('/') != "/eslestir")
            return null
        val parcalar = uri.fragment?.split(".") ?: return null
        if (parcalar.size == 6 && parcalar[0] == "2" &&
            KIMLIK.matches(parcalar[1]) && ANAHTAR.matches(parcalar[2]) &&
            KIMLIK.matches(parcalar[3]) && ANAHTAR.matches(parcalar[4])) {
            val anahtar = runCatching { Base64.decode(parcalar[2], B64) }.getOrNull() ?: return null
            val ad = runCatching { String(Base64.decode(parcalar[5], B64), Charsets.UTF_8) }.getOrNull()
                ?.trim()?.take(80).orEmpty()
            if (anahtar.size != 32 || ad.isBlank()) return null
            return EslesmeKodu(
                parcalar[1],
                anahtar,
                BagliBilgisayar(parcalar[3], parcalar[4], ad),
            )
        }
        if (parcalar.size == 3 && parcalar[0] == "1" &&
            KIMLIK.matches(parcalar[1]) && ANAHTAR.matches(parcalar[2])) {
            val anahtar = runCatching { Base64.decode(parcalar[2], B64) }.getOrNull() ?: return null
            return if (anahtar.size == 32) EslesmeKodu(parcalar[1], anahtar) else null
        }
        return null
    }

    /** null: gönderildi; aksi halde hata mesajı */
    suspend fun gonder(kod: EslesmeKodu, okul: String, tc: String, sifre: String): String? = withContext(Dispatchers.IO) {
        val kimlik = kod.kimlik
        val duz = JSONObject().put("okul", okul).put("tc", tc).put("sifre", sifre)
            .put("t", System.currentTimeMillis() / 1000).toString().toByteArray()
        val nonce = ByteArray(12).also { SecureRandom().nextBytes(it) }
        val sifreleyici = Cipher.getInstance("AES/GCM/NoPadding").apply {
            init(Cipher.ENCRYPT_MODE, SecretKeySpec(kod.anahtar, "AES"), GCMParameterSpec(128, nonce))
            updateAAD(kimlik.toByteArray(Charsets.US_ASCII))
        }
        val paket = Base64.encodeToString(nonce + sifreleyici.doFinal(duz), B64)
        val govde = JSONObject().put("c", paket).toString().toRequestBody("application/json".toMediaType())
        runCatching {
            http.newCall(Request.Builder().url("$SUNUCU/v1/pair/$kimlik").put(govde).build()).execute().use { y ->
                when {
                    y.isSuccessful -> null
                    y.code == 409 -> "Bu QR kod zaten kullanıldı. Bilgisayarda yeni kod oluştur."
                    y.code == 429 -> "Çok fazla deneme yapıldı. Biraz sonra tekrar dene."
                    else -> "Gönderilemedi (sunucu ${y.code})."
                }
            }
        }.getOrElse { "İnternet bağlantısı yok ya da sunucuya ulaşılamadı." }
    }

    suspend fun oturumuKapat(bilgisayar: BagliBilgisayar): String? = withContext(Dispatchers.IO) {
        runCatching {
            http.newCall(
                Request.Builder()
                    .url("$SUNUCU/v1/device/${bilgisayar.id}")
                    .header("X-Device-Secret", bilgisayar.secret)
                    .delete()
                    .build()
            ).execute().use { y ->
                when {
                    y.isSuccessful -> null
                    y.code == 404 -> "Bilgisayar bağlantısı artık sunucuda bulunmuyor."
                    y.code == 429 -> "Çok fazla istek yapıldı. Biraz sonra tekrar dene."
                    else -> "Oturum kapatılamadı (sunucu ${y.code})."
                }
            }
        }.getOrElse { "İnternet bağlantısı yok ya da sunucuya ulaşılamadı." }
    }

    /** true: oturum açık, false: kapalı/kayıt yok, null: geçici ağ hatası */
    suspend fun oturumAcikMi(bilgisayar: BagliBilgisayar): Boolean? = withContext(Dispatchers.IO) {
        runCatching {
            http.newCall(
                Request.Builder()
                    .url("$SUNUCU/v1/device/${bilgisayar.id}")
                    .header("X-Device-Secret", bilgisayar.secret)
                    .get()
                    .build()
            ).execute().use { y ->
                when {
                    y.code == 404 -> false
                    !y.isSuccessful -> null
                    else -> !JSONObject(y.body?.string().orEmpty()).optBoolean("revoked", false)
                }
            }
        }.getOrNull()
    }
}

/** Profil ekranındaki "Bilgisayarda giriş yap" düğmesi: QR okut → onayla → gönder. */
@Composable
fun BilgisayardaGirisDugmesi() {
    val ctx = LocalContext.current
    val obs = Obs.al(ctx)
    val kapsam = rememberCoroutineScope()
    var okunan by remember { mutableStateOf<EslesmeKodu?>(null) }
    var mesaj by remember { mutableStateOf<String?>(null) }
    var gonderiliyor by remember { mutableStateOf(false) }

    val tarayici = rememberLauncherForActivityResult(ScanContract()) { sonuc ->
        val metin = sonuc.contents ?: return@rememberLauncherForActivityResult  // vazgeçildi
        val c = BilgisayarGirisi.coz(metin)
        if (c == null) mesaj = "Bu bir LimeOBS giriş kodu değil. Bilgisayardaki LimeOBS'ta \"Telefonla giriş yap\"a tıkla ve o kodu okut."
        else okunan = c
    }

    fun tara() {
        tarayici.launch(
            ScanOptions()
                .setDesiredBarcodeFormats(ScanOptions.QR_CODE)
                .setPrompt("Bilgisayardaki LimeOBS'un gösterdiği QR kodu okut")
                .setBeepEnabled(false)
                .setOrientationLocked(false)
        )
    }

    OutlinedButton(onClick = { tara() }, modifier = Modifier.fillMaxWidth()) {
        Icon(Icons.Outlined.Computer, null)
        Spacer(Modifier.width(8.dp))
        Text("Bilgisayarda giriş yap (QR)")
    }

    okunan?.let { kod ->
        AlertDialog(
            onDismissRequest = { if (!gonderiliyor) okunan = null },
            title = { Text("Bilgisayarda giriş yapılsın mı?") },
            text = {
                Text(
                    "Bu hesabın bilgileri, kodu okuttuğun bilgisayardaki LimeOBS'a şifreli olarak gönderilecek. " +
                        "Bu kodu yalnızca kendi bilgisayarındaki LimeOBS ekranından okuttuysan onayla."
                )
            },
            confirmButton = {
                TextButton(enabled = !gonderiliyor, onClick = {
                    val bilgi = obs.bilgisayarIcinGiris()
                    if (bilgi == null) {
                        okunan = null
                        mesaj = "Bu telefonda kayıtlı giriş bilgisi yok. Çıkış yapıp tekrar giriş yaptıktan sonra dene."
                        return@TextButton
                    }
                    gonderiliyor = true
                    kapsam.launch {
                        val hata = BilgisayarGirisi.gonder(kod, bilgi.first, bilgi.second, bilgi.third)
                        gonderiliyor = false
                        okunan = null
                        if (hata == null) kod.bilgisayar?.let {
                            Kasa(ctx).bilgisayarEkle(it)
                            BilgisayarGirisi.cihazListesiDegisti()
                        }
                        mesaj = hata ?: "Gönderildi. Bilgisayardaki LimeOBS birkaç saniye içinde giriş yapacak."
                    }
                }) { if (gonderiliyor) CircularProgressIndicator(Modifier.width(20.dp)) else Text("Giriş yap") }
            },
            dismissButton = { TextButton(enabled = !gonderiliyor, onClick = { okunan = null }) { Text("Vazgeç") } },
        )
    }
    mesaj?.let {
        AlertDialog(
            onDismissRequest = { mesaj = null },
            text = { Text(it) },
            confirmButton = { TextButton(onClick = { mesaj = null }) { Text("Tamam") } },
        )
    }
}

/** Profilde bu telefonla bağlanmış bilgisayarları gösterir ve oturumlarını uzaktan kapatır. */
@Composable
fun BagliBilgisayarlar() {
    val ctx = LocalContext.current
    val kasa = remember { Kasa(ctx) }
    val kapsam = rememberCoroutineScope()
    val cihazSurumu = BilgisayarGirisi.cihazSurumu
    var bilgisayarlar by remember(cihazSurumu) { mutableStateOf(kasa.bilgisayarlar()) }
    var kapatilacak by remember { mutableStateOf<BagliBilgisayar?>(null) }
    var kapatiliyor by remember { mutableStateOf(false) }
    var mesaj by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(cihazSurumu) {
        val kapali = bilgisayarlar.filter { BilgisayarGirisi.oturumAcikMi(it) == false }
        if (kapali.isNotEmpty()) {
            kapali.forEach { kasa.bilgisayarSil(it.id) }
            bilgisayarlar = kasa.bilgisayarlar()
        }
    }

    if (bilgisayarlar.isNotEmpty()) {
        Column(Modifier.fillMaxWidth()) {
            Text(
                "Bağlı bilgisayarlar",
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.SemiBold,
                modifier = Modifier.padding(horizontal = 4.dp, vertical = 6.dp),
            )
            bilgisayarlar.forEachIndexed { i, bilgisayar ->
                ListItem(
                    headlineContent = { Text(bilgisayar.name) },
                    supportingContent = { Text("Bu bilgisayardaki LimeOBS oturumunu kapatabilirsin.") },
                    leadingContent = { Icon(Icons.Outlined.Computer, null) },
                    trailingContent = {
                        TextButton(onClick = { kapatilacak = bilgisayar }) {
                            Icon(Icons.AutoMirrored.Outlined.Logout, null)
                            Spacer(Modifier.width(4.dp))
                            Text("Kapat")
                        }
                    },
                )
                if (i < bilgisayarlar.lastIndex) HorizontalDivider()
            }
        }
    }

    kapatilacak?.let { bilgisayar ->
        AlertDialog(
            onDismissRequest = { if (!kapatiliyor) kapatilacak = null },
            title = { Text("Bilgisayar oturumu kapatılsın mı?") },
            text = { Text("${bilgisayar.name} üzerindeki kayıtlı giriş ve açık oturum kapatılacak.") },
            confirmButton = {
                TextButton(enabled = !kapatiliyor, onClick = {
                    kapatiliyor = true
                    kapsam.launch {
                        val hata = BilgisayarGirisi.oturumuKapat(bilgisayar)
                        kapatiliyor = false
                        if (hata == null) {
                            kasa.bilgisayarSil(bilgisayar.id)
                            bilgisayarlar = kasa.bilgisayarlar()
                            BilgisayarGirisi.cihazListesiDegisti()
                            mesaj = "Kapatma isteği gönderildi. Bilgisayar en geç birkaç dakika içinde çıkış yapacak."
                        } else mesaj = hata
                        kapatilacak = null
                    }
                }) {
                    if (kapatiliyor) CircularProgressIndicator(Modifier.width(20.dp)) else Text("Oturumu kapat")
                }
            },
            dismissButton = {
                TextButton(enabled = !kapatiliyor, onClick = { kapatilacak = null }) { Text("Vazgeç") }
            },
        )
    }
    mesaj?.let {
        AlertDialog(
            onDismissRequest = { mesaj = null },
            text = { Text(it) },
            confirmButton = { TextButton(onClick = { mesaj = null }) { Text("Tamam") } },
        )
    }
}

/** Başka bir QR okuyucunun açtığı LimeOBS bağlantısını uygulama içinde onaylatır. */
@Composable
fun HariciBilgisayarGirisi(metin: String, kapat: () -> Unit) {
    val ctx = LocalContext.current
    val obs = remember { Obs.al(ctx) }
    val kapsam = rememberCoroutineScope()
    val kod = remember(metin) { BilgisayarGirisi.coz(metin) }
    var gonderiliyor by remember { mutableStateOf(false) }
    var sonuc by remember { mutableStateOf<String?>(null) }

    if (sonuc != null) {
        AlertDialog(
            onDismissRequest = kapat,
            text = { Text(sonuc!!) },
            confirmButton = { TextButton(onClick = kapat) { Text("Tamam") } },
        )
        return
    }
    AlertDialog(
        onDismissRequest = { if (!gonderiliyor) kapat() },
        title = { Text(if (kod == null) "Geçersiz QR kodu" else "Bilgisayarda giriş yapılsın mı?") },
        text = {
            Text(
                if (kod == null) "Bu bağlantı geçerli bir LimeOBS bilgisayar giriş kodu değil."
                else "Bu hesabın bilgileri kodun oluşturulduğu bilgisayardaki LimeOBS'a uçtan uca şifreli gönderilecek."
            )
        },
        confirmButton = {
            if (kod == null) {
                TextButton(onClick = kapat) { Text("Kapat") }
            } else {
                TextButton(enabled = !gonderiliyor, onClick = {
                    val bilgi = obs.bilgisayarIcinGiris()
                    if (bilgi == null) {
                        sonuc = "Bu telefonda kayıtlı giriş bilgisi yok. Önce LimeOBS hesabına giriş yap."
                        return@TextButton
                    }
                    gonderiliyor = true
                    kapsam.launch {
                        val hata = BilgisayarGirisi.gonder(kod, bilgi.first, bilgi.second, bilgi.third)
                        gonderiliyor = false
                        if (hata == null) kod.bilgisayar?.let {
                            Kasa(ctx).bilgisayarEkle(it)
                            BilgisayarGirisi.cihazListesiDegisti()
                        }
                        sonuc = hata ?: "Gönderildi. Bilgisayardaki LimeOBS birkaç saniye içinde giriş yapacak."
                    }
                }) {
                    if (gonderiliyor) CircularProgressIndicator(Modifier.width(20.dp)) else Text("Giriş yap")
                }
            }
        },
        dismissButton = {
            if (kod != null) TextButton(enabled = !gonderiliyor, onClick = kapat) { Text("Vazgeç") }
        },
    )
}
