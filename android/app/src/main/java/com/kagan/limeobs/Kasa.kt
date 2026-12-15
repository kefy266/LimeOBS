package com.kagan.limeobs

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import org.json.JSONArray
import org.json.JSONObject
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/**
 * Giriş bilgilerini Android Keystore'daki donanım destekli AES anahtarıyla şifreleyip saklar.
 * Şifre hiçbir zaman açık metin olarak diske yazılmaz.
 */
class Kasa(ctx: Context) {
    private val prefs = ctx.getSharedPreferences("limeobs_kasa", Context.MODE_PRIVATE)

    private fun anahtar(): SecretKey {
        val ks = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        (ks.getEntry(TAKMA_AD, null) as? KeyStore.SecretKeyEntry)?.let { return it.secretKey }
        val uretici = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        uretici.init(
            KeyGenParameterSpec.Builder(TAKMA_AD, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256)
                .build()
        )
        return uretici.generateKey()
    }

    fun yaz(tc: String, sifre: String) {
        sifrele("iv", "veri", "$tc\u0000$sifre")
    }

    private fun sifrele(ivAdi: String, veriAdi: String, metin: String) {
        val c = Cipher.getInstance("AES/GCM/NoPadding")
        c.init(Cipher.ENCRYPT_MODE, anahtar())
        val sifreli = c.doFinal(metin.toByteArray(Charsets.UTF_8))
        prefs.edit()
            .putString(ivAdi, Base64.encodeToString(c.iv, Base64.NO_WRAP))
            .putString(veriAdi, Base64.encodeToString(sifreli, Base64.NO_WRAP))
            .apply()
    }

    private fun coz(ivAdi: String, veriAdi: String): String? = runCatching {
        val iv = Base64.decode(prefs.getString(ivAdi, null) ?: return null, Base64.NO_WRAP)
        val veri = Base64.decode(prefs.getString(veriAdi, null) ?: return null, Base64.NO_WRAP)
        val c = Cipher.getInstance("AES/GCM/NoPadding")
        c.init(Cipher.DECRYPT_MODE, anahtar(), GCMParameterSpec(128, iv))
        String(c.doFinal(veri), Charsets.UTF_8)
    }.getOrNull()

    fun oku(): Pair<String, String>? = runCatching {
        val metin = coz("iv", "veri") ?: return null
        metin.substringBefore('\u0000') to metin.substringAfter('\u0000')
    }.getOrNull()

    fun bilgisayarlar(): List<BagliBilgisayar> = runCatching {
        val dizi = JSONArray(coz("pc_iv", "pc_veri") ?: return emptyList())
        (0 until dizi.length()).mapNotNull { i ->
            val o = dizi.optJSONObject(i) ?: return@mapNotNull null
            val id = o.optString("id")
            val gizli = o.optString("secret")
            if (id.isBlank() || gizli.isBlank()) null
            else BagliBilgisayar(id, gizli, o.optString("name", "LimeOBS bilgisayar"))
        }
    }.getOrDefault(emptyList())

    fun bilgisayarEkle(bilgisayar: BagliBilgisayar) {
        val yeni = (bilgisayarlar().filterNot { it.id == bilgisayar.id } + bilgisayar).takeLast(20)
        val dizi = JSONArray()
        yeni.forEach {
            dizi.put(JSONObject().put("id", it.id).put("secret", it.secret).put("name", it.name))
        }
        sifrele("pc_iv", "pc_veri", dizi.toString())
    }

    fun bilgisayarSil(id: String) {
        val kalan = bilgisayarlar().filterNot { it.id == id }
        if (kalan.isEmpty()) {
            prefs.edit().remove("pc_iv").remove("pc_veri").apply()
            return
        }
        val dizi = JSONArray()
        kalan.forEach {
            dizi.put(JSONObject().put("id", it.id).put("secret", it.secret).put("name", it.name))
        }
        sifrele("pc_iv", "pc_veri", dizi.toString())
    }

    /** Akbim ODS bağlantısı (JSON: adres, il, kurum, kurumAd, seviye, numara); çıkışta sil() ile birlikte gider */
    fun odsYaz(json: String) = sifrele("ods_iv", "ods_veri", json)

    fun odsOku(): String? = coz("ods_iv", "ods_veri")

    fun odsSil() {
        prefs.edit().remove("ods_iv").remove("ods_veri").apply()
    }

    fun sil() {
        prefs.edit().clear().apply()
    }

    private companion object {
        const val TAKMA_AD = "limeobs_kasa"
    }
}
