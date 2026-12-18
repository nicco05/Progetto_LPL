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
    """Una singola nota: altezza MIDI (0..127) e articolazione."""
    pitch: int # altezza della nota
    articulation: Articulation = "normal" # se è staccata o legata o nessuna dei due
    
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

""" - Music: i valori principali del dominio (note, pause, accordi, brani).
    - int: parametri numerici per gli operatori (es. semitoni in trasponi)
        e contatori per cicli e ricorsione.
    - bool: condizioni pure per le strutture di controllo (if e while),
        tenute separate dagli interi """
type EVal = int | bool | Music


# ============================================================
# FUNZIONI DI SUPPORTO (creazione e stampa)
# ============================================================

def note_from_name(name: str, octave: int) -> Music:
    # Crea un brano di 1 battito contenente una singola nota (es. Do, 4 -> MIDI 60).
    if name not in NOTE_OFFSETS:
        raise ValueError(f"Nome di nota non valido: {name}")
    pitch = (octave + 1) * 12 + NOTE_OFFSETS[name]
    return Music((frozenset({Note(pitch)}),))


def show_note(note: Note) -> str:
    # Trasforma una Note in testo leggibile (es. Do4, Fa#4., Mi4~).
    octave = (note.pitch // 12) - 1
    base = f"{PITCH_NAMES[note.pitch % 12]}{octave}"
    match note.articulation:
        case "staccato":
            return f"{base}."
        case "legato":
            return f"{base}~"
        case "normal":
            return base


def show_music(music: Music) -> str:
    # Se il brano ha 0 battiti (tupla vuota), stampa direttamente "[]"
    if not music.steps:
        return "[]"

    # Lista vuota dove accumuliamo il testo di ogni battito, uno alla volta
    parts: list[str] = []

    # Scorre il brano un battito (step) alla volta.
    for step in music.steps:
        # l'insieme del battito è vuoto -> è una pausa
        if not step:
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
# PROVA VELOCE DEL PASSO 1
# ============================================================

if __name__ == "__main__":
    do4 = note_from_name("Do", 4)
    accordo_do = Music((
        frozenset({Note(60), Note(64), Note(67)}),
        frozenset(),
        frozenset({Note(61, "staccato")}),
        frozenset({Note(62, "legato")}),
    ))
    print("Singola nota:", show_music(do4))
    print("Pausa:       ", show_music(REST))
    print("Esempio:     ", show_music(accordo_do))