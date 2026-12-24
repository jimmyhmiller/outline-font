package com.example

import kotlin.math.max

data class Score(
    val player: String,
    val points: Int,
)

interface Board {
    fun top(count: Int): List<Score>
}

class MemoryBoard : Board {
    private val scores = mutableListOf<Score>()

    override fun top(count: Int): List<Score> {
        val sorted = scores.sortedByDescending { it.points }
        return sorted.take(max(count, 0))
    }

    suspend fun add(score: Score) {
        if (score.points < 0) {
            return
        }
        scores.add(score)
    }
}

fun main() {
    val board = MemoryBoard()
    println(board.top(3))
}

@Composable
fun Rows(items: List<String>) {
    Column(modifier) {
        items.forEach { Text(it) }
    }
}
