package com.vanshstudio.monsoonmile

import android.os.Build
import android.os.Bundle
import android.view.WindowManager
import androidx.activity.enableEdgeToEdge
import org.godotengine.godot.GodotActivity

/**
 * Hosts the game. The engine forwards pause, resume and Back to the game scripts, which pause play,
 * silence audio and save. This class only sets up the window.
 */
class MainActivity : GodotActivity() {

    override fun onCreate(savedInstanceState: Bundle?) {
        enableEdgeToEdge()
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            // Draw behind the punch hole; the game keeps its controls inside the safe area.
            window.attributes = window.attributes.apply {
                layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES
            }
        }
    }

    override fun onResume() {
        super.onResume()
        refreshSystemBars()
    }

    override fun onGodotMainLoopStarted() {
        super.onGodotMainLoopStarted()
        runOnUiThread { refreshSystemBars() }
    }

    private fun refreshSystemBars() {
        godot?.let {
            it.enableImmersiveMode(true, true)
            it.enableEdgeToEdge(true, true)
        }
    }

    // Options sent by other apps in the launch intent are ignored on purpose.
    override fun getCommandLine(): MutableList<String> = LaunchOptions.build()
}
