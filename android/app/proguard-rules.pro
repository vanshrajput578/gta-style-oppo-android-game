# The engine's native code finds these classes and methods by name (rules from the Godot 4.8 Android template).
-keep class org.godotengine.** { *; }
-keep class ** extends org.godotengine.godot.plugin.GodotPlugin { *; }
-keepattributes *Annotation*
-keepclassmembers class * { @org.godotengine.godot.plugin.UsedByGodot *; }
-keepclasseswithmembernames class * { native <methods>; }
# Readable crash reports
-keepattributes SourceFile,LineNumberTable
