package de.stundenplanwidget.app

import android.app.job.JobInfo
import android.content.Context
import android.os.Build
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

/** Planung des Sofortabrufs (Rückfall des manuellen Abrufs und automatischer Abruf): Netz-Bedingung, Modus (dass keine Frist gesetzt wird, prüft QuellenTest.immediateJobsHaveNoDeadline). */
@RunWith(AndroidJUnit4::class)
class SchedulerJobTest {
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()

    private fun mode(job: JobInfo) = job.extras.getInt(UpdateJobService.EXTRA_MODE, -1)

    @Test fun fallbackJobWaitsForNetworkWithoutDeadline() {
        val job = Scheduler.nowJob(ctx, UpdateJobService.MODE_FORCE, expedited = true)
        assertEquals(JobInfo.NETWORK_TYPE_ANY, job.networkType)
        assertEquals(UpdateJobService.MODE_FORCE, mode(job))
        if (Build.VERSION.SDK_INT >= 31) assertTrue(job.isExpedited)
    }

    @Test fun automaticJobWaitsForNetworkWithoutDeadline() {
        val job = Scheduler.nowJob(ctx, UpdateJobService.MODE_STALE, expedited = false)
        assertEquals(JobInfo.NETWORK_TYPE_ANY, job.networkType)
        assertEquals(UpdateJobService.MODE_STALE, mode(job))
        if (Build.VERSION.SDK_INT >= 31) assertFalse(job.isExpedited)
    }

    @Test fun pendingManualModeIsNeverWeakened() {
        assertEquals(UpdateJobService.MODE_FORCE, Scheduler.mergedMode(UpdateJobService.MODE_STALE, UpdateJobService.MODE_FORCE))
        assertEquals(UpdateJobService.MODE_STALE, Scheduler.mergedMode(UpdateJobService.MODE_STALE, null))
        assertEquals(UpdateJobService.MODE_FORCE, Scheduler.mergedMode(UpdateJobService.MODE_FORCE, UpdateJobService.MODE_STALE))
    }
}
