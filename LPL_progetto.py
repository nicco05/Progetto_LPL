from __future__ import annotations
from dataclasses import dataclass
from typing import Literal

# ============================================================
# 1. DOMINI SEMANTICI
# ============================================================

# Un'articolazione può essere solo una di queste tre stringhe
type Articulation = Literal["normal", "staccato", "legato"]

# Tabella che collega le note di base ai valori a loro associati (nota: str, valore: int)
NOTE_OFFSETS: dict[str, int] = {
    "Do": 0,
    "Re": 2,
    "Mi": 4,
    "Fa": 5,
    "Sol": 7,
    "La": 9,
    "Si": 11,
}

# Nomi usati solo per stampare in modo leggibile un numero MIDI
PITCH_NAMES: tuple[str, ...] = (   # I ... indicano che la tupla ha elementi arbitrari 
    "Do", "Do#", "Re", "Re#", "Mi", "Fa",
    "Fa#", "Sol", "Sol#", "La", "La#", "Si",
)


@dataclass(frozen=True)
class Note:
    """Una singola nota: altezza MIDI (0..127), articolazione e se è tenuta."""
    pitch: int # altezza della nota
    articulation: Articulation = "normal" # se è staccata o legata o nessuna dei due
    tenuta: bool = False # True se la nota continua dal battito precedente (non riattaccata)
    
    # impedisce di creare note impossibili
    def __post_init__(self) -> None:  # -> None perche non restituisce valori
        if not (0 <= self.pitch <= 127):
            raise ValueError(
                f"Altezza MIDI fuori intervallo (0..127): {self.pitch}"
            )


@dataclass(frozen=True)
class Music:
    """Un brano: sequenza di insiemi di note indiciata dal tempo.
    Ogni elemento di `steps` rappresenta un battito (t = 0, 1, 2, ...)
    quindi conta l'ordine.
    Un insieme vuoto frozenset() rappresenta una pausa di un battito.
    ogni fozenset[Note] rappresenta tutte le note che sono suonate 
    contemporaneamente in un battito"""

    steps: tuple[frozenset[Note], ...] # una sequenza di insiemi di note


# Costanti utili del dominio musicale
REST = Music((frozenset(),))   # pausa di 1 battito
EMPTY_MUSIC = Music(())        # brano vuoto di 0 battiti (utile nei cicli)


type EVal = int | bool | Music
""" - Music: i valori principali del dominio (note, pause, accordi, brani).
    - int: parametri numerici per gli operatori (es. semitoni in trasponi)
        e contatori per cicli e ricorsione.
    - bool: condizioni pure per le strutture di controllo (if e while),
        tenute separate dagli interi """

# ============================================================
# FUNZIONI DI SUPPORTO (creazione e stampa)
# ============================================================

def note_from_name(name: str, octave: int) -> Music:
    """ Crea un brano di 1 battito contenente una singola nota (es. Do, 4 -> MIDI 60)."""
    if name not in NOTE_OFFSETS:
        raise ValueError(f"Nome di nota non valido: {name}")
    pitch = (octave + 1) * 12 + NOTE_OFFSETS[name]
    return Music((frozenset({Note(pitch)}),))


def show_note(note: Note) -> str:
    """ Trasforma una Note in testo leggibile (es. Do4, Fa#4., Mi4~, Do4-)."""
    octave = (note.pitch // 12) - 1
    base = f"{PITCH_NAMES[note.pitch % 12]}{octave}"
    match note.articulation:
        case "staccato":
            text = f"{base}."
        case "legato":
            text = f"{base}~"
        case "normal":
            text = base
    if note.tenuta:
        return f"{text}-"
    return text


def show_music(music: Music) -> str:
    # Se il brano ha 0 battiti (tupla vuota), stampa direttamente "[]"
    if not music.steps:
        return "[]"

    # Lista vuota dove accumuliamo il testo di ogni battito, uno alla volta
    parts: list[str] = []

    for step in music.steps:
        if not step: # l'insieme del battito è vuoto -> è una pausa
            parts.append("_")
        # nell'insieme c'è esattamente 1 nota -> nota singola
        elif len(step) == 1:
            # next(iter(step)) è il trucco di Python per tirare fuori l'unico elemento.
            only_note = next(iter(step))
            parts.append(show_note(only_note))

        # ci sono 2 o più note insieme -> è un accordo / armonia
        else:
            # I frozenset non hanno ordine fisso: li ordiniamo dal suono più grave e a parità di altezza per articolazione
            # sorted ordina gli elementi, key gli dice in base a cosa ordinarli
            ordered = sorted(step, key=lambda n: (n.pitch, n.articulation))

            # Trasforma ogni nota in stringa (es. "Do4", "Mi4", "Sol4")
            # e le incolla insieme mettendo ", " in mezzo -> "Do4, Mi4, Sol4"
            chord = ", ".join(show_note(n) for n in ordered)

            # Ci mette le graffe attorno -> "{Do4, Mi4, Sol4}"
            parts.append("{" + chord + "}")

    # Alla fine incolla tutti i battiti con ", " e ci mette le quadre attorno:
    # es. "[{Do4, Mi4, Sol4}, _, Do#4., Re4~]"
    return "[" + ", ".join(parts) + "]"


# ============================================================
# 2. OPERATORI MUSICALI
# ============================================================

def concat(m1: Music, m2: Music) -> Music:
    """Concatenazione nel tempo (m1 + m2): suona m1 e subito dopo m2."""
    return Music(m1.steps + m2.steps) # (a,b)+(1,2)=(a,b,1,2)


def harmony(m1: Music, m2: Music) -> Music:
    """Armonia (m1 | m2): sovrappone m1 e m2 battito per battito.
    Se un brano è più corto dell'altro, i battiti mancanti valgono come pausa.
    """
    max_len = max(len(m1.steps), len(m2.steps))
    empty: frozenset[Note] = frozenset()
    new_steps: list[frozenset[Note]] = []

    for i in range(max_len):
        step1 = m1.steps[i] if i < len(m1.steps) else empty
        step2 = m2.steps[i] if i < len(m2.steps) else empty
        # L'operatore | tra due frozenset fa l'unione degli insiemi
        new_steps.append(step1 | step2)
        # m1=[{Do4,La2},Re4] m2=[Mi3] -> i=0 {Do4,La2,Mi3}  i=1 {Re4} 
        # -> il return è [{Do4,La2,Mi3},{Re4}]
    return Music(tuple(new_steps))

def trasponi(m: Music, semitoni: int) -> Music:
    """Sposta tutte le note di m in alto (semitoni > 0) o in basso (< 0)."""
    new_steps: list[frozenset[Note]] = []

    for step in m.steps:
        new_step = frozenset(
            Note(note.pitch + semitoni, note.articulation, note.tenuta) for note in step
        )
        # per ogni battito, per ogni nota nel singolo battito la traspongo
        # la nuova lista di note diventa un frozenset
        new_steps.append(new_step) # aggiungo il nuovo battito alla nuova lista

    return Music(tuple(new_steps))


def sharp(m: Music) -> Music:
    """Alza di un semitono (diesis)."""
    return trasponi(m, 1)


def flat(m: Music) -> Music:
    """Abbassa di un semitono (bemolle)."""
    return trasponi(m, -1)


def maggiore(m: Music) -> Music:
    """Costruisce la triade maggiore (+0, +4, +7 semitoni)."""
    # unisce +0 e +4, poi a questi unisce +7
    return harmony(harmony(m, trasponi(m, 4)), trasponi(m, 7))


def minore(m: Music) -> Music:
    """Costruisce la triade minore (+0, +3, +7 semitoni)."""
    return harmony(harmony(m, trasponi(m, 3)), trasponi(m, 7))


def _imposta_articolazione(m: Music, art: Articulation) -> Music:
    """Applica la stessa articolazione a tutte le note."""
    new_steps: list[frozenset[Note]] = []

    for step in m.steps:
        new_step = frozenset(Note(note.pitch, art, note.tenuta) for note in step)
        new_steps.append(new_step)

    return Music(tuple(new_steps))


def staccato(m: Music) -> Music:
    """Applica l'articolazione staccato a tutte le note di m."""
    return _imposta_articolazione(m, "staccato")


def legato(m: Music) -> Music:
    """Applica l'articolazione legato a tutte le note di m."""
    return _imposta_articolazione(m, "legato")


def allunga(m: Music, fattore: int) -> Music:
    """Allunga ogni battito di `fattore` volte.
    Il primo battito resta invariato (attacco della nota),
    i `fattore - 1` battiti successivi tengono la nota (tenuta=True).
    """
    if fattore < 1:
        raise ValueError(f"Il fattore di allungamento deve essere >= 1, ricevuto: {fattore}")

    new_steps: list[frozenset[Note]] = []
    for step in m.steps:
        new_steps.append(step) # mette il battito originale nella nuova lista invariato
        step_tenuto = frozenset(
            Note(note.pitch, note.articulation, tenuta=True) for note in step
        )
        for _ in range(fattore - 1):
            new_steps.append(step_tenuto) # aggiunge i battiti tenuti

    return Music(tuple(new_steps))


# ============================================================
# PROVA VELOCE DEL PASSO 2
# ============================================================

if __name__ == "__main__":
    do4 = note_from_name("Do", 4)
    re4 = note_from_name("Re", 4)
    mi4 = note_from_name("Mi", 4)
    la3 = note_from_name("La", 3)

    melodia = concat(concat(do4, re4), mi4)
    basso = allunga(note_from_name("Do", 3), 2)

    print("Melodia:            ", show_music(melodia))
    print("Basso lungo x2:     ", show_music(basso))
    print("Do4 ribattuto:      ", show_music(concat(do4, do4)))
    print("Do4 tenuto x3:      ", show_music(allunga(do4, 3)))
    print("Armonia (lungh div):", show_music(harmony(melodia, basso)))
    print("Accordo Do magg:    ", show_music(maggiore(do4)))
    print("Accordo La min:     ", show_music(minore(la3)))
    print("Fa diesis (sharp):  ", show_music(sharp(note_from_name("Fa", 4))))
    print("Si bemolle (flat):  ", show_music(flat(note_from_name("Si", 4))))
    print("Trasposta +2:       ", show_music(trasponi(melodia, 2)))
    print("Staccato:           ", show_music(staccato(melodia)))
    print("Legato su accordo:  ", show_music(legato(maggiore(do4))))