// kotlinc latest.kt -include-runtime -d latest.jar, then java -jar latest.jar
class Note(val title: String)

fun latest(notes: List<Note>): Note? = notes.lastOrNull()

fun main() {
    val notes = listOf(Note("Bins"))
    println(latest(notes)?.title ?: "no note yet")
    println(latest(emptyList())?.title ?: "no note yet")
}
