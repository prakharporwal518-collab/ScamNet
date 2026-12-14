package com.scamnet.app

import android.Manifest
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.drawable.Icon
import android.net.Uri
import android.os.Build

/** Shows the scam warning notification, with buttons to call 1930 or open Golden Hour Rescue. */
object Notifier {
    private const val CHANNEL = "scam_alerts"

    fun ensureChannel(ctx: Context) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val ch = NotificationChannel(CHANNEL, "Scam alerts", NotificationManager.IMPORTANCE_HIGH)
            ch.description = "Warnings about suspicious messages"
            ctx.getSystemService(NotificationManager::class.java).createNotificationChannel(ch)
        }
    }

    fun warn(ctx: Context, sender: String, v: Verdict) {
        if (Build.VERSION.SDK_INT >= 33 &&
            ctx.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) return
        ensureChannel(ctx)

        val flags = PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        val open = PendingIntent.getActivity(ctx, 0, Intent(ctx, MainActivity::class.java), flags)
        val call = PendingIntent.getActivity(ctx, 1, Intent(Intent.ACTION_DIAL, Uri.parse("tel:1930")), flags)
        val rescue = PendingIntent.getActivity(
            ctx, 2,
            Intent(Intent.ACTION_VIEW, Uri.parse("${ScamNetApi.serverUrl(ctx)}/#rescue")), flags
        )

        val title = "${if (v.level == "HIGH") "⚠ Likely scam" else "Suspicious message"} from $sender (${v.score}/100)"
        val body = (v.reasons.take(3).map { "• $it" } + listOf("Don't click links or share OTPs."))
            .joinToString("\n")

        @Suppress("DEPRECATION")
        val builder = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) Notification.Builder(ctx, CHANNEL)
        else Notification.Builder(ctx).setPriority(Notification.PRIORITY_HIGH)

        val n = builder
            .setSmallIcon(R.drawable.ic_shield)
            .setContentTitle(title)
            .setContentText(v.reasons.firstOrNull() ?: "Be careful with this message")
            .setStyle(Notification.BigTextStyle().bigText(body))
            .setContentIntent(open)
            .setAutoCancel(true)
            .setColor(0xFFC62828.toInt())
            .addAction(Notification.Action.Builder(null as Icon?, "Call 1930", call).build())
            .addAction(Notification.Action.Builder(null as Icon?, "I've been scammed", rescue).build())
            .build()

        ctx.getSystemService(NotificationManager::class.java)
            .notify((System.currentTimeMillis() % Int.MAX_VALUE).toInt(), n)
    }
}
