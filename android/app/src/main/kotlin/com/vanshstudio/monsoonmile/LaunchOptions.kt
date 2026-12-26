package com.vanshstudio.monsoonmile

/** Start-up options handed to the engine. Kept separate from the activity so that they can be unit tested. */
object LaunchOptions {
    val required = listOf("--fullscreen", "--edge_to_edge", "--background_color", "#090E13")

    /** Adds the required options once. Nothing received from outside the app is ever passed on. */
    fun build(): MutableList<String> = required.toMutableList()
}
