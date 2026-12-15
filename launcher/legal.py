"""Inhalte der Impressum-/Quellen-Seite. Neue Quellen einfach unten in CREDITS eintragen."""

# (Titel, Text) - wird als Karte angezeigt
CREDITS = [
    ("Capes von LabyMod / Minecraft Capes",
     "Die mitgelieferten Capes in der Sammlung (Minecraft Experience, Minecraft Anniversary, Mojang Office) "
     "stammen von den Webseiten LabyMod (laby.net) und Minecraft Capes. Die Rechte an den Motiven liegen bei den "
     "jeweiligen Urhebern bzw. bei Mojang Studios."),
    ("Legenden-Insel-Cape",
     "Das Cape mit dem gelben L wurde von NormalGlue48817 selbst gestaltet."),
    ("Minecraft",
     "Minecraft ist eine Marke von Mojang Studios / Microsoft. Legenden Insel ist ein Fan-Projekt und steht in "
     "keiner Verbindung zu Mojang oder Microsoft und wird von ihnen nicht unterstuetzt."),
    ("Fabric",
     "Die Mod nutzt Fabric Loader und Fabric API (Apache-2.0 bzw. MIT-Lizenz, FabricMC)."),
    ("Programmbibliotheken",
     "Der Launcher verwendet customtkinter, Pillow, requests und minecraft-launcher-lib (jeweils mit eigener "
     "Open-Source-Lizenz)."),
]

# Angaben zum Betreiber: hier die echten Daten eintragen (Name, Anschrift, E-Mail). Leer = Hinweis wird gezeigt.
OPERATOR = {
    "Name": "",
    "Anschrift": "",
    "E-Mail": "",
}
OPERATOR_HINT = ("Angaben zum Betreiber (Name, Anschrift, E-Mail) sind noch nicht eingetragen. Sie stehen in "
                 "launcher/legal.py unter OPERATOR.")
