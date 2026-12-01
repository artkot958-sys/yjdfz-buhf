package com.arena.lighttvlauncher

import android.content.ComponentName
import android.content.pm.PackageManager
import android.graphics.drawable.Drawable
import android.util.LruCache
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.view.animation.DecelerateInterpolator
import android.widget.ImageView
import android.widget.TextView
import androidx.recyclerview.widget.RecyclerView

class AppsAdapter(
    private val packageManager: PackageManager,
    private val onAppClick: (AppEntry) -> Unit
) : RecyclerView.Adapter<AppsAdapter.AppViewHolder>() {

    private val items = ArrayList<AppEntry>()
    private val iconCache = LruCache<String, Drawable.ConstantState>(40)

    init {
        setHasStableIds(true)
    }

    fun submitList(apps: List<AppEntry>) {
        items.clear()
        items.addAll(apps)
        notifyDataSetChanged()
    }

    fun itemAt(position: Int): AppEntry? = items.getOrNull(position)

    override fun getItemCount(): Int = items.size

    override fun getItemId(position: Int): Long {
        val item = items[position]
        return (item.packageName + "/" + item.activityName).hashCode().toLong()
    }

    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int): AppViewHolder {
        val view = LayoutInflater.from(parent.context)
            .inflate(R.layout.item_app, parent, false)
        return AppViewHolder(view)
    }

    override fun onBindViewHolder(holder: AppViewHolder, position: Int) {
        val app = items[position]
        holder.name.text = app.label
        holder.itemView.contentDescription = app.label
        holder.icon.setImageDrawable(loadIcon(app))
        holder.itemView.setOnClickListener { onAppClick(app) }
        holder.itemView.onFocusChangeListener = View.OnFocusChangeListener { view, hasFocus ->
            animateFocus(view, hasFocus)
        }
    }

    override fun onViewRecycled(holder: AppViewHolder) {
        holder.itemView.animate().cancel()
        holder.itemView.scaleX = 1f
        holder.itemView.scaleY = 1f
        holder.itemView.translationZ = 0f
        super.onViewRecycled(holder)
    }

    private fun loadIcon(app: AppEntry): Drawable {
        val key = app.packageName + "/" + app.activityName
        iconCache.get(key)?.let { state ->
            return state.newDrawable()
        }

        val drawable = try {
            packageManager.getActivityIcon(ComponentName(app.packageName, app.activityName))
        } catch (_: Exception) {
            packageManager.defaultActivityIcon
        }
        drawable.constantState?.let { iconCache.put(key, it) }
        return drawable
    }

    private fun animateFocus(view: View, hasFocus: Boolean) {
        view.animate().cancel()
        view.animate()
            .scaleX(if (hasFocus) 1.07f else 1f)
            .scaleY(if (hasFocus) 1.07f else 1f)
            .translationZ(if (hasFocus) 12f else 0f)
            .setDuration(150L)
            .setInterpolator(DecelerateInterpolator())
            .start()
    }

    class AppViewHolder(itemView: View) : RecyclerView.ViewHolder(itemView) {
        val icon: ImageView = itemView.findViewById(R.id.appIcon)
        val name: TextView = itemView.findViewById(R.id.appName)
    }
}
