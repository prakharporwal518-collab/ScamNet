package com.scamnet.app

/**
 * Small on-device version of the backend rules, used when the phone can't reach the server,
 * so warnings still work with no internet.
 */
object OfflineRules {
    private data class Rule(val weight: Int, val reason: String, val patterns: List<Regex>)

    private fun rx(vararg p: String) = p.map { Regex(it, RegexOption.IGNORE_CASE) }

    private val rules = listOf(
        Rule(15, "Creates urgency or pressure to act fast",
            rx("\\burgent\\b", "\\bimmediately\\b", "within \\d+ ?(hours|hrs|minutes|mins)", "last chance", "turant", "jaldi")),
        Rule(20, "Threatens account block, arrest or legal action",
            rx("\\bblock(ed)?\\b", "\\bsuspend", "\\barrest\\b", "legal action", "disconnect", "band ho jayega")),
        Rule(20, "Asks for KYC / PAN / Aadhaar update", rx("\\bkyc\\b", "aadhaa?r", "re-?verify")),
        Rule(20, "Promises an unexpected prize, refund or cashback",
            rx("\\bwon\\b", "\\blottery\\b", "\\bprize\\b", "\\bcashback\\b", "\\breward\\b", "\\brefund\\b")),
        Rule(25, "Asks for OTP, PIN, password or card details",
            rx("share (the )?otp", "\\bpin\\b", "\\bcvv\\b", "\\bpassword\\b", "card (number|details)")),
        Rule(30, "Offers easy money, jobs or guaranteed returns",
            rx("work from home", "part[- ]time job", "guaranteed (return|profit)", "telegram", "earn .* daily")),
        Rule(20, "Asks you to pay, scan a QR or approve a collect request",
            rx("\\bpay (now|rs|₹)", "scan (the )?qr", "collect request", "processing fee", "registration fee")),
    )
    private val link = Regex("(https?://\\S+|www\\.\\S+|\\b[a-z0-9-]+\\.(xyz|top|click|link|online|site|live|info)\\b)", RegexOption.IGNORE_CASE)
    private val riskyTld = Regex("\\.(xyz|top|click|link|online|site|live|info)\\b", RegexOption.IGNORE_CASE)

    fun check(text: String): Verdict {
        var score = 0
        val reasons = mutableListOf<String>()
        for (r in rules) {
            if (r.patterns.any { it.containsMatchIn(text) }) {
                score += r.weight
                reasons += r.reason
            }
        }
        link.findAll(text).forEach { m ->
            if (riskyTld.containsMatchIn(m.value)) {
                score += 20
                reasons += "Link uses a high-risk domain (${m.value})"
            }
        }
        score = score.coerceIn(0, 100)
        val level = when {
            score >= 70 -> "HIGH"
            score >= 30 -> "MEDIUM"
            else -> "LOW"
        }
        val advice = if (level == "LOW") listOf("No strong scam signals found. Never share OTPs or PINs.")
        else listOf(
            "Do not click the link or reply.",
            "Never share OTP, UPI PIN or CVV.",
            "If you already paid, call 1930 now.",
        )
        return Verdict(score, level, reasons, advice, fromServer = false)
    }
}
