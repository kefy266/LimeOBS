package com.kagan.limeobs

import android.util.Base64
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.width
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Computer
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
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
 * Bilgisayarın gösterdiği QR: https://lime.kaganefe.com/eslestir#1.<kimlik>.<anahtar>
 * Telefon, kullanıcı onaylayınca okul adresini, T.C.'yi ve şifreyi bu anahtarla AES-256-GCM ile şifreleyip aracı sunucuya
 * bırakır; bilgisayar alıp çözer. Anahtar QR'dan çıkmaz (# sonrası sunucuya gitmez), sunucu yalnızca şifreli veri görür.
 */
object BilgisayarGirisi {
    private const val SUNUCU = "https://lime.kaganefe.com"
    private val KALIP = Regex("""^${Regex.escape(SUNUCU)}/eslestir#1\.([A-Za-z0-9_-]{22,64})\.([A-Za-z0-9_-]{43})$""")
    private val http = OkHttpClient.Builder().connectTimeout(10, TimeUnit.SECONDS).readTimeout(15, TimeUnit.SECONDS).build()
    private const val B64 = Base64.URL_SAFE or Base64.NO_PADDING or Base64.NO_WRAP

    /** QR geçerli bir LimeOBS giriş koduysa (kimlik, anahtar); değilse null. Yalnızca LimeOBS sunucusu kabul edilir. */
    fun coz(metin: String): Pair<String, ByteArray>? {
        val m = KALIP.matchEntire(metin.trim()) ?: return null
        val anahtar = runCatching { Base64.decode(m.groupValues[2], B64) }.getOrNull() ?: return null
        return if (anahtar.size == 32) m.groupValues[1] to anahtar else null
    }

    /** null: gönderildi; aksi halde hata mesajı */
    suspend fun gonder(kimlik: String, anahtar: ByteArray, okul: String, tc: String, sifre: String): String? = withContext(Dispatchers.IO) {
        val duz = JSONObject().put("okul", okul).put("tc", tc).put("sifre", sifre)
            .put("t", System.currentTimeMillis() / 1000).toString().toByteArray()
        val nonce = ByteArray(12).also { SecureRandom().nextBytes(it) }
        val sifreleyici = Cipher.getInstance("AES/GCM/NoPadding").apply {
            init(Cipher.ENCRYPT_MODE, SecretKeySpec(anahtar, "AES"), GCMParameterSpec(128, nonce))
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
}

/** Profil ekranındaki "Bilgisayarda giriş yap" düğmesi: QR okut → onayla → gönder. */
@Composable
fun BilgisayardaGirisDugmesi() {
    val ctx = LocalContext.current
    val obs = Obs.al(ctx)
    val kapsam = rememberCoroutineScope()
    var okunan by remember { mutableStateOf<Pair<String, ByteArray>?>(null) }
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

    okunan?.let { (kimlik, anahtar) ->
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
                        val hata = BilgisayarGirisi.gonder(kimlik, anahtar, bilgi.first, bilgi.second, bilgi.third)
                        gonderiliyor = false
                        okunan = null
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
