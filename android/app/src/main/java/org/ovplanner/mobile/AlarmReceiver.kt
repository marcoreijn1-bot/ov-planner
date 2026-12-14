package org.ovplanner.mobile

import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.os.Build

class AlarmReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val kind = intent.getStringExtra("kind") ?: return
        val message = intent.getStringExtra("message") ?: "OV Planner-melding"
        val channel = "ovplanner_reminders"
        val nm = context.getSystemService(NotificationManager::class.java)
        if (Build.VERSION.SDK_INT >= 26) nm.createNotificationChannel(
            NotificationChannel(channel, "OV Planner-meldingen", NotificationManager.IMPORTANCE_HIGH))
        val notification = android.app.Notification.Builder(context, if (Build.VERSION.SDK_INT >= 26) channel else "")
            .setSmallIcon(android.R.drawable.ic_lock_idle_alarm)
            .setContentTitle(when(kind) { "wake" -> "Wektijd"; "rain_gear" -> "Neem regenkleding mee"; else -> "Avondplanning" })
            .setContentText(message).setAutoCancel(true).build()
        nm.notify(intent.getStringExtra("id")?.hashCode() ?: kind.hashCode(), notification)
    }
}

class BootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action == Intent.ACTION_BOOT_COMPLETED || intent.action == AlarmManagerAction.EXACT_PERMISSION_CHANGED) {
            LocalAlarmScheduler(context).restoreAll()
        }
    }
}
private object AlarmManagerAction { const val EXACT_PERMISSION_CHANGED = "android.app.action.SCHEDULE_EXACT_ALARM_PERMISSION_STATE_CHANGED" }
