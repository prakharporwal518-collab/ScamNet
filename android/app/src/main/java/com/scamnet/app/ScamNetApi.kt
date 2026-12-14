package com.scamnet.app

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

/** Result shown to the user, whether it came from the server or the offline fallback. */
data class Verdict(
    val score: Int,
    val level: String,
    val reasons: List<String>,
    val advice: List<String>,
    val fromServer: Boolean,
)

/** Talks to the ScamNet backend. Call only from a background thread. */
object ScamNetApi {
    private const val PREFS = "scamnet"
    private const val KEY_URL = "server_url"
    const val DEFAULT_URL = "http://192.168.1.5:8000"

    fun serverUrl(ctx: Context): String =
        ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString(KEY_URL, DEFAULT_URL) ?: DEFAULT_URL

    fun setServerUrl(ctx: Context, url: String) {
        ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
            .putString(KEY_URL, url.trim().trimEnd('/')).apply()
    }

    /** True if the backend answers /api/health. */
    fun ping(ctx: Context): Boolean = try {
        val conn = URL("${serverUrl(ctx)}/api/health").openConnection() as HttpURLConnection
        conn.connectTimeout = 4000
        conn.readTimeout = 4000
        val ok = conn.responseCode == 200
        conn.disconnect()
        ok
    } catch (e: Exception) {
        false
    }

    /**
     * Sends a real message to the backend (POST /api/events), which scores it and adds it to the
     * live feed. If the server can't be reached, falls back to the on-device rules.
     */
    fun check(ctx: Context, text: String, sender: String?, source: String = "sms"): Verdict {
        return try {
            val body = JSONObject()
                .put("text", text)
                .put("sender", sender ?: JSONObject.NULL)
                .put("source", source)
                .put("device", android.os.Build.MODEL)
            val conn = URL("${serverUrl(ctx)}/api/events").openConnection() as HttpURLConnection
            conn.requestMethod = "POST"
            conn.connectTimeout = 5000
            conn.readTimeout = 8000
            conn.doOutput = true
            conn.setRequestProperty("Content-Type", "application/json; charset=utf-8")
            conn.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            if (conn.responseCode !in 200..299) throw IllegalStateException("HTTP ${conn.responseCode}")
            val json = JSONObject(conn.inputStream.bufferedReader().use { it.readText() })
            conn.disconnect()
            Verdict(
                score = json.getInt("risk_score"),
                level = json.getString("risk_level"),
                reasons = json.getJSONArray("reasons").toList(),
                advice = json.getJSONArray("advice").toList(),
                fromServer = true,
            )
        } catch (e: Exception) {
            OfflineRules.check(text)
        }
    }

    private fun JSONArray.toList(): List<String> = (0 until length()).map { getString(it) }
}
