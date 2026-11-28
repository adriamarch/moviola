"""Text d'ajuda (dreceres de teclat)."""
from __future__ import annotations


HELP = """<h3>Dreceres</h3><table cellpadding=3>
<tr><td><b>Espai</b></td><td>Reprodueix / pausa</td></tr>
<tr><td><b>← →</b></td><td>Un fotograma enrere / endavant</td></tr>
<tr><td><b>Inici / Fi</b></td><td>Principi / final del projecte</td></tr>
<tr><td><b>Re Pàg / Av Pàg</b></td><td>Punt d'edició anterior / següent</td></tr>
<tr><td><b>S</b></td><td>Divideix al cap de lectura (clips seleccionats, o tots si no n'hi ha cap)</td></tr>
<tr><td><b>Supr</b></td><td>Elimina · <b>Maj+Supr</b> elimina i tanca el buit</td></tr>
<tr><td><b>Ctrl+C / X / V / D</b></td><td>Copia / retalla / enganxa / duplica</td></tr>
<tr><td><b>Ctrl+A</b></td><td>Selecciona-ho tot</td></tr>
<tr><td><b>Ctrl+clic · Maj+clic</b></td><td>Afegeix / treu un clip de la selecció</td></tr>
<tr><td><b>Ctrl+Z / Ctrl+Y</b></td><td>Desfés / refés</td></tr>
<tr><td><b>Ctrl+roda</b></td><td>Zoom de la línia de temps · <b>Z</b> ajusta tot el projecte</td></tr>
<tr><td><b>N</b></td><td>Activa / desactiva l'imant</td></tr>
<tr><td><b>Maj+← →</b></td><td>Salta 1 segon enrere / endavant</td></tr>
<tr><td><b>M</b></td><td>Afegeix / treu un marcador · <b>Ctrl+← →</b> marcador anterior / següent</td></tr>
<tr><td><b>I · O · Alt+X</b></td><td>Marca entrada / sortida del rang · esborra el rang (s'exporta només aquest tros)</td></tr>
<tr><td><b>F11</b></td><td>Pantalla completa</td></tr>
<tr><td><b>Ctrl+Maj+P</b></td><td>Preferències</td></tr>
<tr><td><b>Ctrl+I</b></td><td>Importa mitjans</td></tr>
<tr><td><b>Ctrl+S · Ctrl+Maj+S</b></td><td>Desa · desa com…</td></tr>
<tr><td><b>Ctrl+E</b></td><td>Exporta</td></tr>
<tr><td><b>Q · W</b></td><td>Retalla l'inici / el final del clip fins al cap de lectura i tanca el buit (ripple)</td></tr>
<tr><td><b>Ctrl+Maj+A</b></td><td>Selecciona tots els clips des del cap de lectura cap endavant</td></tr>
<tr><td><b>Ctrl+Alt+C · Ctrl+Alt+V</b></td><td>Copia / enganxa els efectes d'un clip a d'altres</td></tr>
<tr><td><b>Ctrl+Alt+R</b></td><td>Restableix tots els efectes dels clips seleccionats</td></tr>
<tr><td><b>Ctrl+Maj+T</b></td><td>Edita el text del clip seleccionat en una finestra</td></tr>
<tr><td><b>Ctrl+Maj+F</b></td><td>Cerca i substitueix als textos del projecte</td></tr>
<tr><td><b>Ctrl+L</b></td><td>Bucle del rang In/Out durant la reproducció</td></tr>
<tr><td><b>Ctrl+Alt+S</b></td><td>Desa el fotograma actual com a imatge (PNG / JPEG)</td></tr>
<tr><td><b>Ctrl+Maj+C</b></td><td>Copia el fotograma del visor (amb efectes) al porta-retalls</td></tr>
<tr><td><b>Visor: cantonades</b></td><td>Amplia / redueix el clip (la cantonada oposada es queda fixa) · <b>Maj</b>: estira lliurement · <b>Alt</b>: des del centre</td></tr>
<tr><td><b>Visor: vores</b></td><td>Estira només aquest costat (amplada o alçada) · <b>Alt</b>: des del centre</td></tr>
<tr><td><b>Visor: cercle superior</b></td><td>Gira el clip · <b>Maj</b>: de 15° en 15° · imant als 45°</td></tr>
<tr><td><b>Visor: dins del clip</b></td><td>Mou el clip · <b>Maj</b>: en un sol eix · <b>Ctrl</b>: sense imant · roda: zoom · Maj+roda: mida del text · doble clic: restableix</td></tr>
<tr><td><b>T</b></td><td>Afegeix un clip de text al cap de lectura · escriu-lo a l'inspector (Text) i arrossega'l pel visor · roda: mida</td></tr>
<tr><td><b>Visor: clic dret</b></td><td>Ajusta, omple o estira al llenç · centra · gira 90° · emmiralla · restableix</td></tr>
<tr><td><b>C</b></td><td>Retalla el vídeo sobre el visor: arrossega les vores o les cantonades del rectangle (<b>Maj</b>: manté la proporció · <b>Alt</b>: simètric · clic dret: proporcions 16:9, 9:16, 1:1…) · <b>Retorn</b> aplica · <b>Esc</b> cancel·la</td></tr>
<tr><td><b>G</b></td><td>Guies de composició (terços) i marges segurs al visor</td></tr>
<tr><td><b>B</b></td><td>Compara: mostra l'original sense efectes (només previsualització)</td></tr></table>
<p><b>Novetats de la versió 7:</b> retall de les vores, croma (pantalla verda / blava), zoom animat (Ken Burns), normalització de volum, fusió entre clips (Ctrl+Alt+F), fades ràpids i marca d'aigua (Fitxer › Marca d'aigua).</p>
<p><b>Novetats de la versió 6:</b> zoom, posició, rotació i emmirallat per clip; matís, gamma, temperatura, desenfocament, nitidesa i vinyeta;
«looks» de color d'un clic; reducció de soroll i millora de la veu; requadre de fons als textos; eliminació automàtica de silencis;
tancament de buits; exportació de subtítols (.srt) i de capítols de YouTube a partir dels marcadors.</p>
<p>Arrossega les vores d'un clip per retallar-lo. Els botons de la capçalera de cada pista amaguen o silencien (ull / altaveu) i bloquegen (cadenat).
Pots arrossegar fitxers des de l'explorador directament a la finestra.</p>
<p>El projecte es desa automàticament cada minut en una còpia de recuperació, per si l'aplicació es tanca inesperadament.</p>
<p><b>Novetats de la versió 7.2:</b> textos molt més complets: editor de diverses línies, estils d'un clic, color lliure, contorn, ombra i requadre
configurables, interlineat, opacitat, majúscules / minúscules, tipografies pròpies (.ttf / .otf) i animacions d'entrada i sortida (fosa, puja, baixa, esquerra, dreta).
Fitxer › Importa subtítols (.srt) crea un clip de text per cada subtítol. Reproducció: ara pots moure el cap de lectura o saltar a un altre punt
mentre el vídeo va sonant i la reproducció continua des d'allà, sense tornar enrere.</p>
<p><b>Novetats de la versió 7.3:</b> nous menús <i>Text</i> i <i>Efectes</i> al costat de Visualitza. Tots els paràmetres es poden ajustar des del menú
(valors ràpids, puja / baixa, valor exacte i restableix); les opcions actives es marquen i un punt indica què s'ha modificat. Estils de text propis,
cerca i substitueix als textos, més «looks», retalls de cinema, moviment (zoom animat) i fosa d'entrada i sortida.</p>
<p><b>Novetats de la versió 7.1:</b> la previsualització ara mostra tots els efectes (color, retall, zoom, posició, rotació, emmirallat, desenfocament,
vinyeta, croma, text, opacitat, fades, marca d'aigua) i totes les pistes de vídeo a la vegada. Nous efectes: <i>pixelat</i>, <i>gra de pel·lícula</i> i <i>negatiu</i>.
Visualitza › guies de composició, comparació amb l'original, qualitat de la previsualització i còpia del fotograma al porta-retalls.</p>
<p style='color:#8b919c'>La previsualització és una aproximació ràpida: el volum per sobre del 100 % només se sent a l'exportació, i el croma, el gra i la nitidesa poden diferir una mica del resultat final.</p>"""
