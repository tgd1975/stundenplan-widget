#if canImport(AppKit)
import StundenplanMac

StundenplanApp.main()
#else
print("StundenplanWidget läuft nur unter macOS.")
#endif
