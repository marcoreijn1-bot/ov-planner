package org.ovplanner.mobile

import android.app.Activity
import android.provider.Settings
import android.net.Uri
import android.os.Build
import android.Manifest
import android.content.pm.PackageManager
import android.os.Bundle
import android.view.ViewGroup

import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView
import java.util.concurrent.Executors

class MainActivity : Activity() {
    private val executor=Executors.newSingleThreadExecutor()
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val box=LinearLayout(this).apply { orientation=LinearLayout.VERTICAL; setPadding(32,48,32,32) }
        val title=TextView(this).apply { text="OV Planner · lokale wekkers"; textSize=22f }
        val token=EditText(this).apply { hint="Server-synchronisatiesleutel"; inputType=0x81 }
        SecureStore.token(this)?.let { token.setText(it) }
        val status=TextView(this).apply { text="Lokale alarmen blijven actief zonder internet. Handmatige Klok-alarmen worden niet gewijzigd." }
        val permission=Button(this).apply { text="Toestemmingen instellen"; setOnClickListener {
            if (Build.VERSION.SDK_INT >= 31 && !getSystemService(android.app.AlarmManager::class.java).canScheduleExactAlarms()) {
                startActivity(android.content.Intent(Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM, Uri.parse("package:$packageName")))
            }
            if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 7)
            }
        } }
        val sync=Button(this).apply { text="Bewaar sleutel en synchroniseer" }
        sync.setOnClickListener {
            runCatching { SecureStore.saveToken(this@MainActivity,token.text.toString()) }
                .onFailure { status.text="Sleutel opslaan mislukt."; return@setOnClickListener }
            status.text="Synchroniseren…"
            executor.execute { val result=ServerSync.sync(this@MainActivity); runOnUiThread {
                status.text=result.fold({ PlanSyncJob.schedule(this@MainActivity); "Bevestigd ingestelde planner-alarmen: $it; achtergrond-sync elke 30 min." },{"Synchronisatie mislukt; bestaande lokale alarmen blijven behouden."})
            } }
        }
        box.addView(title); box.addView(token); box.addView(permission); box.addView(sync); box.addView(status)
        setContentView(box,ViewGroup.LayoutParams(-1,-1))
    }
    override fun onDestroy() { executor.shutdown(); super.onDestroy() }
}
