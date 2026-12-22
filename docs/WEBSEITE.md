# Legenden Insel als Website und App

Das Plugin liefert die Website selbst aus (Startseite mit Code-Eingabe, Installationshinweis und die App unter `/app`).
Der Feed ist nur mit einem Code vom Server nutzbar: `/feed` im Spiel gibt einen Code, ohne Anmeldung liefert die Schnittstelle nichts aus.

## Damit "App installieren" auf dem Handy erscheint

Handys erlauben die Installation nur ueber **https**. Das Plugin spricht nur http auf Port 8085.
Davor muss also ein Dienst, der https macht. Der einfachste Weg ist Cloudflare:

1. Die Domain `legendeninsel.net` liegt bei Cloudflare (kostenloser Plan reicht).
2. Eine Unteradresse waehlen, zum Beispiel `app.legendeninsel.net`.
3. Entweder ein DNS-Eintrag (Typ A) auf die IP des Servers mit eingeschaltetem orangefarbenen Wolken-Symbol (Proxy),
   dann in Cloudflare unter "Rules" den Port 8085 zulassen (oder Cloudflare Tunnel verwenden: `cloudflared tunnel --url http://localhost:8085`),
4. In `plugins/LegendenInsel/config.yml`:
   ```
   feed:
     enabled: true
     port: 8085
     public-url: "https://app.legendeninsel.net"
   ```
5. Server neu starten. Im Spiel `/feed` ausprobieren.

Hat dein Server-Host schon eine Web-Weiterleitung (z. B. ein Panel mit "Domains" oder "Reverse Proxy"), reicht dort eine Weiterleitung von
`https://app.legendeninsel.net` auf `http://127.0.0.1:8085`.
