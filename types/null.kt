// kotlinc null.kt: refused on purpose, because the note may be missing
class Note(val title: String)

fun latest(notes: List<Note>): Note? = notes.lastOrNull()

fun main() {
    val notes = listOf(Note("Bins"))
    println(latest(notes).title)
}
