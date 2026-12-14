package org.ovplanner.mobile

import android.app.job.JobParameters
import android.app.job.JobService
import android.app.job.JobInfo
import android.app.job.JobScheduler
import android.content.ComponentName
import android.content.Context
import java.util.concurrent.Executors

class PlanSyncJob : JobService() {
    private val executor=Executors.newSingleThreadExecutor()
    override fun onStartJob(params: JobParameters): Boolean {
        executor.execute {
            val result=ServerSync.sync(this)
            if (result.isFailure) StatusReporter.report(this,null,"SYNC_FAILED")
            jobFinished(params, result.isFailure)
        }
        return true
    }
    override fun onStopJob(params: JobParameters): Boolean = true
    override fun onDestroy() { executor.shutdown(); super.onDestroy() }
    companion object {
        fun schedule(context: Context) {
            val service=ComponentName(context,PlanSyncJob::class.java)
            val job=JobInfo.Builder(4701,service)
                .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY)
                .setPersisted(true)
                .setPeriodic(30*60*1000L)
                .build()
            context.getSystemService(JobScheduler::class.java).schedule(job)
        }
    }
}
