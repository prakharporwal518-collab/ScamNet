package com.scamnet.app

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.provider.Telephony

/** Runs for every real SMS that arrives, checks it and warns the user if it looks like a scam. */
class SmsReceiver : BroadcastReceiver() {

    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action != Telephony.Sms.Intents.SMS_RECEIVED_ACTION) return
        val parts = Telephony.Sms.Intents.getMessagesFromIntent(intent) ?: return
        if (parts.isEmpty()) return

        // A long SMS arrives in several parts; join them per sender.
        val bySender = parts.groupBy { it.displayOriginatingAddress ?: "Unknown" }
            .mapValues { (_, msgs) -> msgs.joinToString("") { it.displayMessageBody ?: "" } }

        val pending = goAsync()
        val appContext = context.applicationContext
        Thread {
            try {
                for ((sender, body) in bySender) {
                    if (body.isBlank()) continue
                    val verdict = ScamNetApi.check(appContext, body, sender, "sms")
                    History.add(appContext, sender, body, verdict)
                    if (verdict.level != "LOW") Notifier.warn(appContext, sender, verdict)
                }
            } finally {
                pending.finish()
            }
        }.start()
    }
}
