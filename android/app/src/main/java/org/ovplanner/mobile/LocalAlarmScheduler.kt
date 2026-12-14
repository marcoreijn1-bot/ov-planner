package org.ovplanner.mobile

import android.app.AlarmManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.os.Build
import java.util.UUID

class LocalAlarmScheduler(private val context: Context) {
    private val manager = context.getSystemService(AlarmManager::class.java)
    private val prefs = context.getSharedPreferences("planner_alarms", Context.MODE_PRIVATE)

    fun schedule(spec: AlarmSpec): Boolean {
        if (spec.atMillis <= System.currentTimeMillis()) return false
        if (Build.VERSION.SDK_INT >= 31 && !manager.canScheduleExactAlarms()) return false
        val requestCode = stableCode(spec.id)
        val intent = Intent(context, AlarmReceiver::class.java).setAction("org.ovplanner.ALARM.${spec.id}")
            .putExtra("kind", spec.kind).putExtra("message", spec.message).putExtra("id", spec.id)
        // Request code+action namespaced to this app; never enumerate/alter other apps' alarms.
        val pi = PendingIntent.getBroadcast(context, requestCode, intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        manager.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, spec.atMillis, pi)
        val accepted = PendingIntent.getBroadcast(context, requestCode, intent,
            PendingIntent.FLAG_NO_CREATE or PendingIntent.FLAG_IMMUTABLE) != null
        if (accepted) prefs.edit().putString(spec.id, "${spec.atMillis}|${spec.kind}|${spec.message}").apply()
        return accepted
    }

    fun reconcile(specs: List<AlarmSpec>, replaceStale: Boolean): List<String> {
        val confirmed = specs.filter { schedule(it) }.map { it.id }
        if (replaceStale && confirmed.size == specs.size) cancelPlannerAlarmsNotIn(confirmed.toSet())
        return confirmed
    }

    private fun cancelPlannerAlarmsNotIn(activeIds: Set<String>) {
        val editor=prefs.edit()
        for (id in prefs.all.keys) {
            if (id in activeIds) continue
            val intent=Intent(context,AlarmReceiver::class.java).setAction("org.ovplanner.ALARM.$id")
            val pi=PendingIntent.getBroadcast(context,stableCode(id),intent,
                PendingIntent.FLAG_NO_CREATE or PendingIntent.FLAG_IMMUTABLE)
            if (pi != null) { manager.cancel(pi); pi.cancel() }
            editor.remove(id)
        }
        editor.apply()
    }

    fun restoreAll(): Int {
        if (Build.VERSION.SDK_INT >= 31 && !manager.canScheduleExactAlarms()) return 0
        var count = 0
        for ((id, packed) in prefs.all) {
            if (packed !is String) continue
            val parts = packed.split('|', limit=3)
            if (parts.size != 3) continue
            val spec = parts[0].toLongOrNull()?.let { AlarmSpec(id, it, parts[1], parts[2]) } ?: continue
            if (schedule(spec)) count++
        }
        return count
    }

    fun confirmedIds(): Set<String> = prefs.all.keys
    private fun stableCode(id: String) = UUID.nameUUIDFromBytes(id.toByteArray()).hashCode()
}
