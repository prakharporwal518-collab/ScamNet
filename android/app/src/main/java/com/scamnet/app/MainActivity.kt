package com.scamnet.app

import android.Manifest
import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Telephony
import android.text.InputType
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import java.text.DateFormat
import java.util.Date

/**
 * One screen: connection to the laptop running the backend, permissions, a manual checker,
 * "scan my inbox", the big "I've been scammed" button and recent results.
 */
class MainActivity : Activity() {

    private val navy = Color.parseColor("#1F3A5F")
    private val red = Color.parseColor("#C62828")
    private val orange = Color.parseColor("#C76A00")
    private val green = Color.parseColor("#2E7D32")

    private lateinit var root: LinearLayout
    private lateinit var status: TextView
    private lateinit var urlInput: EditText
    private lateinit var manualInput: EditText
    private lateinit var manualResult: TextView
    private lateinit var historyBox: LinearLayout

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        Notifier.ensureChannel(this)
        buildUi()
        askPermissions()
    }

    override fun onResume() {
        super.onResume()
        refreshHistory()
        testConnection()
    }

    // ---------- UI ----------
    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()

    private fun card(): LinearLayout = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        setPadding(dp(16), dp(14), dp(16), dp(14))
        background = GradientDrawable().apply { setColor(Color.WHITE); cornerRadius = dp(12).toFloat() }
        layoutParams = LinearLayout.LayoutParams(-1, -2).apply { setMargins(0, 0, 0, dp(12)) }
        elevation = dp(1).toFloat()
    }

    private fun heading(text: String) = TextView(this).apply {
        this.text = text; textSize = 17f; setTypeface(typeface, Typeface.BOLD); setTextColor(Color.parseColor("#1C2430"))
        setPadding(0, 0, 0, dp(6))
    }

    private fun body(text: String) = TextView(this).apply {
        this.text = text; textSize = 14f; setTextColor(Color.parseColor("#637083"))
    }

    private fun button(text: String, color: Int = navy, onClick: () -> Unit) = Button(this).apply {
        this.text = text; isAllCaps = false; setTextColor(Color.WHITE); textSize = 15f
        background = GradientDrawable().apply { setColor(color); cornerRadius = dp(8).toFloat() }
        layoutParams = LinearLayout.LayoutParams(-1, -2).apply { setMargins(0, dp(8), 0, 0) }
        setOnClickListener { onClick() }
    }

    private fun buildUi() {
        root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(16), dp(16), dp(16), dp(24))
            setBackgroundColor(Color.parseColor("#F3F5F8"))
        }

        // Header
        root.addView(TextView(this).apply {
            text = "ScamNet"; textSize = 26f; setTypeface(typeface, Typeface.BOLD); setTextColor(navy)
        })
        root.addView(body("Stop the scam. Trace the money. Catch the network.").apply { setPadding(0, 0, 0, dp(14)) })

        // SOS
        root.addView(button("I've been scammed", red) { openRescue() }.apply {
            textSize = 20f; setPadding(0, dp(18), 0, dp(18))
        })
        root.addView(View(this).apply { layoutParams = LinearLayout.LayoutParams(1, dp(12)) })

        // Connection
        val conn = card()
        conn.addView(heading("Connect to ScamNet server"))
        conn.addView(body("Run the backend on your laptop, keep the phone on the same Wi-Fi, and enter the laptop's address."))
        urlInput = EditText(this).apply {
            setText(ScamNetApi.serverUrl(this@MainActivity))
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_URI
            hint = ScamNetApi.DEFAULT_URL
        }
        conn.addView(urlInput)
        conn.addView(button("Save and test") {
            ScamNetApi.setServerUrl(this, urlInput.text.toString()); testConnection()
        })
        status = body("Checking…").apply { setPadding(0, dp(8), 0, 0) }
        conn.addView(status)
        root.addView(conn)

        // Protection status / permissions
        val perm = card()
        perm.addView(heading("Automatic SMS protection"))
        perm.addView(body("ScamNet checks every new SMS and warns you if it looks like a scam. Codes are masked before anything is saved."))
        perm.addView(button("Grant permissions") { askPermissions() })
        perm.addView(button("Scan my last 10 SMS") { scanInbox() })
        root.addView(perm)

        // Manual check
        val manual = card()
        manual.addView(heading("Check a message"))
        manualInput = EditText(this).apply {
            hint = "Paste a WhatsApp message, SMS or link"; minLines = 3; gravity = Gravity.TOP
        }
        manual.addView(manualInput)
        manual.addView(button("Check") { checkManual() })
        manualResult = TextView(this).apply { textSize = 14f; setPadding(0, dp(10), 0, 0) }
        manual.addView(manualResult)
        root.addView(manual)

        // History
        val hist = card()
        val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL }
        row.addView(heading("Recent checks").apply { layoutParams = LinearLayout.LayoutParams(0, -2, 1f) })
        row.addView(TextView(this).apply {
            text = "Clear"; setTextColor(navy); setPadding(dp(8), dp(4), 0, dp(4))
            setOnClickListener { History.clear(this@MainActivity); refreshHistory() }
        })
        hist.addView(row)
        historyBox = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        hist.addView(historyBox)
        root.addView(hist)

        setContentView(ScrollView(this).apply { addView(root) })
    }

    private fun levelColor(level: String) = when (level) {
        "HIGH" -> red; "MEDIUM" -> orange; else -> green
    }

    private fun refreshHistory() {
        historyBox.removeAllViews()
        val items = History.all(this)
        if (items.isEmpty()) {
            historyBox.addView(body("No messages checked yet. Send yourself a test SMS or tap \"Scan my last 10 SMS\"."))
            return
        }
        val fmt = DateFormat.getTimeInstance(DateFormat.SHORT)
        for (item in items) {
            historyBox.addView(LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL
                setPadding(0, dp(8), 0, dp(8))
                addView(TextView(this@MainActivity).apply {
                    text = "${item.level} ${item.score}  ·  ${item.sender}  ·  ${fmt.format(Date(item.time))}"
                    setTextColor(levelColor(item.level)); setTypeface(typeface, Typeface.BOLD); textSize = 13f
                })
                addView(TextView(this@MainActivity).apply {
                    text = item.snippet; textSize = 14f; setTextColor(Color.parseColor("#1C2430"))
                })
                if (item.reasons.isNotEmpty()) addView(body(item.reasons.joinToString("\n") { r -> "• $r" }).apply { textSize = 13f })
            })
        }
    }

    // ---------- actions ----------
    private fun testConnection() {
        status.text = "Checking…"
        status.setTextColor(Color.parseColor("#637083"))
        Thread {
            val ok = ScamNetApi.ping(this)
            runOnUiThread {
                if (ok) {
                    status.text = "● Connected. Messages appear live on the web dashboard."
                    status.setTextColor(green)
                } else {
                    status.text = "● Server not reachable. Warnings still work using on-device rules."
                    status.setTextColor(orange)
                }
            }
        }.start()
    }

    private fun checkManual() {
        val text = manualInput.text.toString().trim()
        if (text.isEmpty()) return
        manualResult.text = "Checking…"
        Thread {
            val v = ScamNetApi.check(this, text, "Manual check", "app")
            History.add(this, "Manual check", text, v)
            runOnUiThread {
                manualResult.setTextColor(levelColor(v.level))
                manualResult.text = buildString {
                    append("${v.level} RISK — ${v.score}/100")
                    if (!v.fromServer) append(" (offline check)")
                    append("\n\n")
                    if (v.reasons.isNotEmpty()) append(v.reasons.joinToString("\n") { "• $it" }).append("\n\n")
                    append(v.advice.joinToString("\n") { "→ $it" })
                }
                refreshHistory()
            }
        }.start()
    }

    private fun scanInbox() {
        if (checkSelfPermission(Manifest.permission.READ_SMS) != PackageManager.PERMISSION_GRANTED) {
            askPermissions(); return
        }
        Thread {
            val found = mutableListOf<Pair<String, String>>()
            contentResolver.query(
                Telephony.Sms.Inbox.CONTENT_URI,
                arrayOf(Telephony.Sms.ADDRESS, Telephony.Sms.BODY),
                null, null, "${Telephony.Sms.DATE} DESC"
            )?.use { c ->
                while (c.moveToNext() && found.size < 10) {
                    found += (c.getString(0) ?: "Unknown") to (c.getString(1) ?: "")
                }
            }
            var risky = 0
            for ((sender, text) in found.reversed()) {
                if (text.isBlank()) continue
                val v = ScamNetApi.check(this, text, sender, "sms-inbox")
                History.add(this, sender, text, v)
                if (v.level != "LOW") risky++
            }
            runOnUiThread {
                refreshHistory()
                AlertDialog.Builder(this)
                    .setTitle("Inbox scan done")
                    .setMessage("Checked ${found.size} messages. $risky look suspicious.")
                    .setPositiveButton("OK", null).show()
            }
        }.start()
    }

    private fun openRescue() {
        AlertDialog.Builder(this)
            .setTitle("Golden Hour Rescue")
            .setMessage(
                "Act fast — the first hour matters most.\n\n" +
                    "1. Call 1930 (Cyber Crime Helpline).\n" +
                    "2. Call your bank using the number on your card or the bank's official app.\n" +
                    "3. Prepare your complaint with ScamNet and submit it on cybercrime.gov.in."
            )
            .setPositiveButton("Call 1930") { _, _ ->
                startActivity(Intent(Intent.ACTION_DIAL, Uri.parse("tel:1930")))
            }
            .setNeutralButton("Prepare complaint") { _, _ ->
                startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("${ScamNetApi.serverUrl(this)}/#rescue")))
            }
            .setNegativeButton("Close", null)
            .show()
    }

    private fun askPermissions() {
        val needed = mutableListOf(Manifest.permission.RECEIVE_SMS, Manifest.permission.READ_SMS)
        if (Build.VERSION.SDK_INT >= 33) needed += Manifest.permission.POST_NOTIFICATIONS
        val missing = needed.filter { checkSelfPermission(it) != PackageManager.PERMISSION_GRANTED }
        if (missing.isNotEmpty()) requestPermissions(missing.toTypedArray(), 1)
    }
}
