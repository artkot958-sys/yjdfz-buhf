package com.arena.lighttvlauncher

import android.app.Activity
import android.content.ComponentName
import android.content.Intent
import android.content.pm.PackageManager
import android.content.pm.ResolveInfo
import android.os.Bundle
import android.view.KeyEvent
import android.view.View
import android.view.animation.DecelerateInterpolator
import android.widget.TextView
import android.widget.Toast
import androidx.recyclerview.widget.GridLayoutManager
import androidx.recyclerview.widget.RecyclerView
import java.text.Collator
import java.util.Locale
import java.util.concurrent.Executors
import java.util.concurrent.atomic.AtomicInteger
import kotlin.math.roundToInt

class MainActivity : Activity() {

    private lateinit var appsGrid: RecyclerView
    private lateinit var emptyView: TextView
    private lateinit var layoutManager: GridLayoutManager
    private lateinit var appsAdapter: AppsAdapter
    private lateinit var favoriteTiles: List<View>

    private val loader = Executors.newSingleThreadExecutor()
    private val loadGeneration = AtomicInteger(0)
    private var installedApps: List<AppEntry> = emptyList()
    private var spanCount = 6

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        hideSystemUi()
        setContentView(R.layout.activity_main)

        appsGrid = findViewById(R.id.appsGrid)
        emptyView = findViewById(R.id.emptyView)
        favoriteTiles = listOf(
            findViewById(R.id.tileYouTube),
            findViewById(R.id.tileVk),
            findViewById(R.id.tileVpn),
            findViewById(R.id.tilePlay)
        )

        spanCount = if (resources.displayMetrics.widthPixels >= 1280) 6 else 5
        layoutManager = GridLayoutManager(this, spanCount)
        appsAdapter = AppsAdapter(packageManager, ::launchApp)
        appsGrid.layoutManager = layoutManager
        appsGrid.adapter = appsAdapter
        appsGrid.setHasFixedSize(true)
        appsGrid.itemAnimator = null

        setupFavorites()
        favoriteTiles.first().requestFocus()
    }

    override fun onResume() {
        super.onResume()
        hideSystemUi()
        loadInstalledApps()
    }

    override fun onDestroy() {
        loadGeneration.incrementAndGet()
        loader.shutdownNow()
        super.onDestroy()
    }

    override fun onWindowFocusChanged(hasFocus: Boolean) {
        super.onWindowFocusChanged(hasFocus)
        if (hasFocus) hideSystemUi()
    }

    override fun dispatchKeyEvent(event: KeyEvent): Boolean {
        if (event.action == KeyEvent.ACTION_DOWN && event.repeatCount == 0) {
            val focused = currentFocus

            if (event.keyCode == KeyEvent.KEYCODE_DPAD_DOWN) {
                val favoriteIndex = favoriteTiles.indexOf(focused)
                if (favoriteIndex >= 0 && appsAdapter.itemCount > 0) {
                    val targetColumn = if (favoriteTiles.size == 1) {
                        0
                    } else {
                        (favoriteIndex * (spanCount - 1).toFloat() /
                            (favoriteTiles.size - 1)).roundToInt()
                    }
                    focusAppAt(targetColumn.coerceAtMost(appsAdapter.itemCount - 1))
                    return true
                }
            }

            if (event.keyCode == KeyEvent.KEYCODE_DPAD_UP && focused != null) {
                val holder = appsGrid.findContainingViewHolder(focused)
                val position = holder?.bindingAdapterPosition ?: RecyclerView.NO_POSITION
                if (position in 0 until spanCount) {
                    val column = position % spanCount
                    val favoriteIndex = if (spanCount == 1) {
                        0
                    } else {
                        (column * (favoriteTiles.size - 1).toFloat() /
                            (spanCount - 1)).roundToInt()
                    }
                    favoriteTiles[favoriteIndex].requestFocus()
                    return true
                }
            }
        }
        return super.dispatchKeyEvent(event)
    }

    @Suppress("DEPRECATION")
    override fun onBackPressed() {
        // HOME-экран не закрывается. Назад возвращает фокус в начало избранного.
        if (currentFocus != favoriteTiles.first()) {
            favoriteTiles.first().requestFocus()
        }
    }

    private fun setupFavorites() {
        favoriteTiles.forEach { tile ->
            tile.onFocusChangeListener = View.OnFocusChangeListener { view, hasFocus ->
                view.animate().cancel()
                view.animate()
                    .scaleX(if (hasFocus) 1.06f else 1f)
                    .scaleY(if (hasFocus) 1.06f else 1f)
                    .translationZ(if (hasFocus) 14f else 0f)
                    .setDuration(150L)
                    .setInterpolator(DecelerateInterpolator())
                    .start()
            }
        }

        favoriteTiles[0].setOnClickListener {
            launchFirstAvailable(
                "com.google.android.youtube.tv",
                "com.google.android.youtube",
                "org.smarttube.stable"
            )
        }
        favoriteTiles[1].setOnClickListener {
            launchFirstAvailable(
                "com.vk.vkvideo",
                "com.vk.tv",
                "com.vkontakte.android"
            )
        }
        favoriteTiles[2].setOnClickListener { launchVpnApp() }
        favoriteTiles[3].setOnClickListener {
            launchFirstAvailable("com.android.vending")
        }
    }

    private fun loadInstalledApps() {
        val generation = loadGeneration.incrementAndGet()
        loader.execute {
            val apps = queryLaunchableApps()
            runOnUiThread {
                if (isFinishing || isDestroyed || generation != loadGeneration.get()) return@runOnUiThread
                installedApps = apps
                appsAdapter.submitList(apps)
                emptyView.visibility = if (apps.isEmpty()) View.VISIBLE else View.GONE
                if (apps.isEmpty()) emptyView.setText(R.string.no_apps)
            }
        }
    }

    private fun queryLaunchableApps(): List<AppEntry> {
        val byPackage = LinkedHashMap<String, AppEntry>()

        // Сначала TV-активности: для ТВ-приложений это обычно правильная точка входа.
        queryCategory(Intent.CATEGORY_LEANBACK_LAUNCHER).forEach { info ->
            appEntry(info)?.let { byPackage[it.packageName] = it }
        }
        queryCategory(Intent.CATEGORY_LAUNCHER).forEach { info ->
            appEntry(info)?.let { app ->
                if (!byPackage.containsKey(app.packageName)) {
                    byPackage[app.packageName] = app
                }
            }
        }

        val collator = Collator.getInstance(Locale.getDefault())
        return byPackage.values
            .filter { it.packageName != packageName }
            .sortedWith { left, right -> collator.compare(left.label, right.label) }
    }

    private fun queryCategory(category: String): List<ResolveInfo> {
        val intent = Intent(Intent.ACTION_MAIN).addCategory(category)
        return try {
            packageManager.queryIntentActivities(intent, 0)
        } catch (_: Exception) {
            emptyList()
        }
    }

    private fun appEntry(info: ResolveInfo): AppEntry? {
        val activityInfo = info.activityInfo ?: return null
        val label = info.loadLabel(packageManager)?.toString()?.trim().orEmpty()
        return AppEntry(
            label = label.ifEmpty { activityInfo.packageName },
            packageName = activityInfo.packageName,
            activityName = activityInfo.name
        )
    }

    private fun launchApp(app: AppEntry) {
        val explicit = Intent(Intent.ACTION_MAIN)
            .addCategory(Intent.CATEGORY_LAUNCHER)
            .setComponent(ComponentName(app.packageName, app.activityName))
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED)
        try {
            startActivity(explicit)
        } catch (_: Exception) {
            val fallback = findLaunchIntent(app.packageName)
            if (fallback != null) {
                try {
                    startActivity(fallback)
                } catch (_: Exception) {
                    showNotInstalled()
                }
            } else {
                showNotInstalled()
            }
        }
    }

    private fun launchFirstAvailable(vararg packageNames: String) {
        for (candidate in packageNames) {
            val intent = findLaunchIntent(candidate) ?: continue
            try {
                startActivity(intent)
                return
            } catch (_: Exception) {
                // Проверяем следующий подходящий пакет.
            }
        }
        showNotInstalled()
    }

    private fun launchVpnApp() {
        val keywords = listOf("vpn", "v2ray", "wireguard", "outline")
        val match = installedApps.firstOrNull { app ->
            val searchable = (app.label + " " + app.packageName).lowercase(Locale.ROOT)
            keywords.any(searchable::contains)
        }

        if (match != null) {
            launchApp(match)
        } else {
            showNotInstalled()
        }
    }

    private fun findLaunchIntent(targetPackage: String): Intent? {
        val intent = try {
            packageManager.getLeanbackLaunchIntentForPackage(targetPackage)
                ?: packageManager.getLaunchIntentForPackage(targetPackage)
        } catch (_: Exception) {
            null
        }
        return intent?.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED)
    }

    private fun focusAppAt(position: Int) {
        layoutManager.scrollToPositionWithOffset(position, 0)
        appsGrid.post {
            layoutManager.findViewByPosition(position)?.requestFocus()
        }
    }

    private fun showNotInstalled() {
        Toast.makeText(this, R.string.app_not_installed, Toast.LENGTH_LONG).show()
    }

    @Suppress("DEPRECATION")
    private fun hideSystemUi() {
        window.decorView.systemUiVisibility =
            View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY or
                View.SYSTEM_UI_FLAG_FULLSCREEN or
                View.SYSTEM_UI_FLAG_HIDE_NAVIGATION or
                View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN or
                View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION or
                View.SYSTEM_UI_FLAG_LAYOUT_STABLE
    }
}
