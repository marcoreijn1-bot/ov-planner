package org.ovplanner.mobile

import java.time.Instant
import java.time.ZoneId
import org.json.JSONObject

/** Deterministic parser/validator, independent of Android framework for unit testing. */
data class AlarmSpec(val id: String, val atMillis: Long, val kind: String, val message: String)
object PlanParser {
    fun parse(root: JSONObject): List<AlarmSpec> {
        val alarms = root.optJSONArray("alarms") ?: return emptyList()
        val records = (0 until alarms.length()).map { i ->
            val a = alarms.getJSONObject(i)
            mapOf("id" to a.optString("id", null), "at" to a.optString("at", null),
                "kind" to a.optString("kind", null), "message" to a.optString("message", "OV Planner-melding"))
        }
        return parseRecords(records)
    }

    /** Pure parser seam used by local JVM regression tests. */
    fun parseRecords(records: List<Map<String, String?>>): List<AlarmSpec> {
        return records.map { a ->
            val id = requireNotNull(a["id"]) { "missing planner alarm id" }
            require(id.matches(Regex("[A-Za-z0-9._:-]{1,120}"))) { "invalid planner alarm id" }
            val instant = Instant.parse(requireNotNull(a["at"]) { "missing alarm time" })
            val kind = requireNotNull(a["kind"]) { "missing alarm kind" }
            require(kind in setOf("wake", "evening", "rain_gear")) { "unknown alarm kind" }
            AlarmSpec(id, instant.toEpochMilli(), kind, a["message"] ?: "OV Planner-melding")
        }.also { specs -> require(specs.map { it.id }.distinct().size == specs.size) { "duplicate alarm id" } }
    }
}
