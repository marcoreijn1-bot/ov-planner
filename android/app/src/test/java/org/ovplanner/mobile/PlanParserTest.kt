package org.ovplanner.mobile

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test
import java.time.Instant

class PlanParserTest {
    private fun record(id: String = "wake:2099-12-14", at: String = "2099-12-14T06:42:00+01:00",
                       kind: String = "wake", message: String? = null) =
        mapOf("id" to id, "at" to at, "kind" to kind, "message" to message)

    @Test fun parsesOffsetTimestampAndPreservesNotificationText() {
        val parsed = PlanParser.parseRecords(listOf(record(message = "Regenjas"))).single()
        assertEquals(Instant.parse("2099-12-14T05:42:00Z").toEpochMilli(), parsed.atMillis)
        assertEquals("wake", parsed.kind)
        assertEquals("Regenjas", parsed.message)
    }

    @Test fun acceptsSupportedReminderKinds() {
        val parsed = PlanParser.parseRecords(listOf(record(kind="wake"), record(id="evening:2099-12-14",kind="evening"), record(id="rain:2099-12-14",kind="rain_gear")))
        assertEquals(setOf("wake", "evening", "rain_gear"), parsed.map { it.kind }.toSet())
    }

    @Test fun rejectsDuplicateIdsAndUnknownKinds() {
        assertThrows(IllegalArgumentException::class.java) { PlanParser.parseRecords(listOf(record(), record())) }
        assertThrows(IllegalArgumentException::class.java) { PlanParser.parseRecords(listOf(record(kind="manual-clock"))) }
    }

    @Test fun rejectsMalformedTimestampAndUnsafeAlarmId() {
        assertThrows(Exception::class.java) { PlanParser.parseRecords(listOf(record(at="tomorrow"))) }
        assertThrows(IllegalArgumentException::class.java) { PlanParser.parseRecords(listOf(record(id="../../manual"))) }
    }
}
