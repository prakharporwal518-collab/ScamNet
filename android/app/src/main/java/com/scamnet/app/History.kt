package com.scamnet.app

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject

/** Keeps the last 30 checks on the phone so the app can show them. Codes are masked. */
object History {
    private const val PREFS = "scamnet_history"
    private const val KEY = "items"
    private const val MAX = 30

    data class Item(val time: Long, val sender: String, val snippet: String, val level: String, val score: Int, val reasons: List<String>)

    private fun mask(text: String): String =
        text.replace(Regex("\\b\\d{4,8}\\b"), "****").take(140)

    @Synchronized
    fun add(ctx: Context, sender: String?, text: String, v: Verdict) {
        val prefs = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val arr = JSONArray(prefs.getString(KEY, "[]"))
        val item = JSONObject()
            .put("time", System.currentTimeMillis())
            .put("sender", sender ?: "Unknown")
            .put("snippet", mask(text))
            .put("level", v.level)
            .put("score", v.score)
            .put("reasons", JSONArray(v.reasons))
        val next = JSONArray().put(item)
        for (i in 0 until minOf(arr.length(), MAX - 1)) next.put(arr.getJSONObject(i))
        prefs.edit().putString(KEY, next.toString()).apply()
    }

    fun all(ctx: Context): List<Item> {
        val arr = JSONArray(ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString(KEY, "[]"))
        return (0 until arr.length()).map { i ->
            val o = arr.getJSONObject(i)
            val r = o.getJSONArray("reasons")
            Item(o.getLong("time"), o.getString("sender"), o.getString("snippet"), o.getString("level"),
                o.getInt("score"), (0 until r.length()).map { r.getString(it) })
        }
    }

    fun clear(ctx: Context) {
        ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().remove(KEY).apply()
    }
}
