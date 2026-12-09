@testable import StundenplanCore

/** Im Datenkern gilt die gemeinsame Einstellungsdatei; der Mac setzt seine eigene (`Config` mit Widget-Fenstern) ein. */
typealias Store = ConfigStore<BasicConfig>
