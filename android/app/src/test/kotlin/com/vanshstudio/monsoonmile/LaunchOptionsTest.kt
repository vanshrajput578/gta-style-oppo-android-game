package com.vanshstudio.monsoonmile

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class LaunchOptionsTest {
    @Test fun containsEveryRequiredOptionOnce() {
        val o = LaunchOptions.build()
        LaunchOptions.required.forEach { r -> assertEquals(1, o.count { it == r }) }
    }

    @Test fun callersCannotChangeTheDefaults() {
        LaunchOptions.build().add("--debug_opengl")
        assertFalse(LaunchOptions.build().contains("--debug_opengl"))
    }

    @Test fun backgroundColourIsAValidHexColour() {
        val o = LaunchOptions.build()
        assertTrue(Regex("#[0-9A-F]{6}").matches(o[o.indexOf("--background_color") + 1]))
    }
}
