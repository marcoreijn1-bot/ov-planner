package org.ovplanner.mobile

import android.content.Context
import java.net.HttpURLConnection
import java.net.URL
import org.json.JSONArray
import org.json.JSONObject

object StatusReporter {
    fun report(context: Context, alarmId: String?, status: String, confirmedIds: List<String> = emptyList()): Boolean = runCatching {
            val token = SecureStore.token(context) ?: error("missing token")
            val url = URL(BuildConfig.PLANNER_BASE_URL.trimEnd('/') + "/api/mobile/alarm-status")
            check(url.protocol == "https") { "HTTPS verplicht" }
            val c = url.openConnection() as HttpURLConnection
            c.connectTimeout=8000; c.readTimeout=8000; c.requestMethod="POST"; c.doOutput=true
            c.setRequestProperty("Authorization","Bearer $token")
            c.setRequestProperty("Content-Type","application/json")
            val ids=JSONArray(); confirmedIds.forEach(ids::put)
            c.outputStream.use { it.write(JSONObject().put("alarm_id",alarmId).put("status",status).put("confirmed_ids",ids).toString().toByteArray()) }
            val accepted = c.responseCode == 200
            c.disconnect()
            accepted
        }.getOrDefault(false)
}
