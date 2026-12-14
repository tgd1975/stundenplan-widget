namespace ProbeWidget;

/// <summary>Die Adaptive-Card-Vorlagen der vier Probe-Widgets. Die Werte kommen aus den Daten, Größe, Thema und
/// Anmeldestatus meldet das Board selbst (<c>$host</c>).</summary>
internal static class Vorlagen
{
    const string Kopf = """
        "type": "AdaptiveCard",
        "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
        "version": "1.5",
        """;

    // Zeile mit allem, was das Board über sich verrät.
    const string HostZeile = """
        {
            "type": "TextBlock",
            "text": "Board: Größe ${$host.widgetSize}, Thema ${$host.hostTheme}, Aktionen ${$host.isUserContextAuthenticated}",
            "wrap": true, "size": "small", "spacing": "none"
        }
        """;

    /// <summary>Widget „Probe: Bild“ – das Testbild, eine Rauschfläche und Knöpfe für Pixel, Dichte, Gewicht und Hintergrund.</summary>
    public static readonly string Bild = "{" + Kopf + """
        "body": [
            { "type": "TextBlock", "text": "${titel}", "wrap": true, "size": "small", "weight": "bolder" },
            { "type": "Image", "url": "${bild}", "width": "${bildBreite}", "altText": "${altText}" },
            { "type": "Image", "url": "${rauschen}", "width": "${rauschenBreite}", "altText": "Rauschfläche", "$when": "${rauschenDa}" },
            { "type": "TextBlock", "text": "${info}", "wrap": true, "size": "small", "isSubtle": true },
        """ + HostZeile + """
        ],
        "actions": [
            { "type": "Action.Execute", "title": "Pixel −", "verb": "px-" },
            { "type": "Action.Execute", "title": "Pixel +", "verb": "px+" },
            { "type": "Action.Execute", "title": "1× / 2× Dichte", "verb": "dichte" },
            { "type": "Action.Execute", "title": "Bytes −", "verb": "gew-" },
            { "type": "Action.Execute", "title": "Bytes +", "verb": "gew+" },
            { "type": "Action.Execute", "title": "Hell / Dunkel", "verb": "bg" }
        ]
        }
        """;

    /// <summary>Widgets „Probe: Maße“, „nur klein“, „nur mittel“ – eine Leiter aus Balken in 25-Pixel-Schritten.</summary>
    public static readonly string Masse = "{" + Kopf + """
        "body": [
            { "type": "TextBlock", "text": "${titel}", "wrap": true, "size": "small", "weight": "bolder" },
            { "type": "TextBlock", "text": "${info}", "wrap": true, "size": "small", "isSubtle": true, "spacing": "none" },
        """ + HostZeile + """
            ,
            { "type": "Container", "spacing": "small", "items": [
                { "$data": "${balken}", "type": "Image", "url": "${url}", "width": "${breite}", "altText": "${text}", "spacing": "none" }
            ] }
        ],
        "actions": [
            { "type": "Action.Execute", "title": "Neu laden (${zaehler})", "verb": "neu" }
        ]
        }
        """;
}
