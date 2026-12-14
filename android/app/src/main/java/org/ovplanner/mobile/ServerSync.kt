package org.ovplanner.mobile

import android.content.Context
import java.net.HttpURLConnection
import java.net.URL
import org.json.JSONObject

object ServerSync {
    fun sync(context: Context): Result<Int> = runCatching {
        val token = SecureStore.token(context) ?: error("Synchronisatiesleutel ontbreekt")
        val endpoint = BuildConfig.PLANNER_BASE_URL.trimEnd('/') + "/api/mobile/plan"
        val connection = URL(endpoint).openConnection() as HttpURLConnection
        connection.connectTimeout = 10000; connection.readTimeout = 15000
        connection.requestMethod = "GET"
        connection.setRequestProperty("Authorization", "Bearer $token")
        connection.setRequestProperty("Accept", "application/json")
        try {
            check(connection.url.protocol == "https") { "HTTPS verplicht" }
            check(connection.responseCode == 200) { "Server antwoordde HTTP ${connection.responseCode}" }
            val plan = JSONObject(connection.inputStream.bufferedReader().use { it.readText() })
            val specs = PlanParser.parse(plan)
            val scheduler = LocalAlarmScheduler(context)
            val confirmed = scheduler.reconcile(specs, plan.optBoolean("replace", false))
            check(confirmed.size == specs.size) { "Exact-alarm permission missing or alarm time has passed" }
            check(StatusReporter.report(context, null, "SYNC_CONFIRMED", confirmed)) { "Server heeft geen alarmbevestiging opgeslagen" }
            confirmed.size
        } finally { connection.disconnect() }
    }
}
