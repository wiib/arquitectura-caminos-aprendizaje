package ec.edu.ucuenca.tesis.edge.verifier

import kotlin.math.pow

/** Expresión matemática del desarrollo del estudiante (solo lo que aparece en 8.º–10.º de EGB). */
sealed interface Expr {
    /** [text] conserva cómo se escribió el número: sus decimales fijan la tolerancia de redondeo. */
    data class Number(val text: String, val value: Rational) : Expr
    data class Variable(val name: Char) : Expr
    data object Pi : Expr
    data class Sqrt(val arg: Expr) : Expr
    data class Neg(val arg: Expr) : Expr
    data class Factorial(val arg: Expr) : Expr
    data class Percent(val arg: Expr) : Expr
    /** op: + - × / ^ y ± (dos valores). */
    data class Binary(val op: Char, val a: Expr, val b: Expr) : Expr
    /** P(n, k) o C(n, k). */
    data class Counting(val name: Char, val n: Expr, val k: Expr) : Expr
}

/** Variables del currículo: x e y. Cualquier otra palabra o letra es un rótulo («V prisma», «m», «cos θ»). */
val VARIABLES = setOf('x', 'y')

private val SUPERSCRIPTS = mapOf(
    '⁰' to '0', '¹' to '1', '²' to '2', '³' to '3', '⁴' to '4', '⁵' to '5', '⁶' to '6', '⁷' to '7', '⁸' to '8',
    '⁹' to '9', '⁻' to '-',
)
private val SUPERSCRIPT_RUN = Regex("[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+")
private val UNIT = Regex("""(?<=[\d)])\s*(?:cm|mm|km|kg|m|g)(?:\^\(\d\))?(?![\p{L}\d])""")

/** Notación uniforme: signos tipográficos, superíndices como ^(…), sin unidades ni «$». */
fun normalizeMath(text: String): String {
    var t = text.replace('−', '-').replace('·', '×').replace('*', '×').replace('÷', '/').replace("$", "")
    t = SUPERSCRIPT_RUN.replace(t) { m -> "^(" + m.value.map { SUPERSCRIPTS.getValue(it) }.joinToString("") + ")" }
    return UNIT.replace(t, "").trim()
}

object Expressions {
    /** null si el texto no es una expresión completa (p. ej. contiene palabras). */
    fun parse(text: String): Expr? = try {
        Parser(tokenize(normalizeMath(text))).parseAll()
    } catch (e: IllegalArgumentException) {
        null
    }

    fun eval(e: Expr, env: Map<Char, Num> = emptyMap()): List<Num> = when (e) {
        is Expr.Number -> listOf(Num.Exact(e.value))
        is Expr.Variable -> listOf(env[e.name] ?: throw ArithmeticException("variable sin valor: ${e.name}"))
        Expr.Pi -> listOf(Num.Approx(Math.PI))
        is Expr.Sqrt -> eval(e.arg, env).map { it.sqrt() }
        is Expr.Neg -> eval(e.arg, env).map { -it }
        is Expr.Factorial -> eval(e.arg, env).map { it.factorial() }
        is Expr.Percent -> eval(e.arg, env).map { it / Num.of(100) }
        is Expr.Counting -> combine(eval(e.n, env), eval(e.k, env)) { n, k ->
            listOf(if (e.name == 'P') permutations(n, k) else combinations(n, k))
        }
        is Expr.Binary -> combine(eval(e.a, env), eval(e.b, env)) { a, b ->
            when (e.op) {
                '+' -> listOf(a + b)
                '-' -> listOf(a - b)
                '×' -> listOf(a * b)
                '/' -> listOf(a / b)
                '^' -> listOf(a.pow(b))
                else -> listOf(a + b, a - b) // ±
            }
        }
    }

    private fun combine(xs: List<Num>, ys: List<Num>, f: (Num, Num) -> List<Num>) = xs.flatMap { x -> ys.flatMap { y -> f(x, y) } }

    fun variables(e: Expr): Set<Char> = when (e) {
        is Expr.Variable -> setOf(e.name)
        is Expr.Sqrt -> variables(e.arg)
        is Expr.Neg -> variables(e.arg)
        is Expr.Factorial -> variables(e.arg)
        is Expr.Percent -> variables(e.arg)
        is Expr.Binary -> variables(e.a) + variables(e.b)
        is Expr.Counting -> variables(e.n) + variables(e.k)
        else -> emptySet()
    }

    /** Media unidad del último decimal escrito: «41.57» → 0.005; «17.86 %» → 0.00005; enteros → 0. */
    fun roundingTolerance(e: Expr): Double = when (e) {
        is Expr.Number -> e.text.substringAfter('.', "").length.let { if (it == 0) 0.0 else 0.5 * 10.0.pow(-it) }
        is Expr.Neg -> roundingTolerance(e.arg)
        is Expr.Percent -> roundingTolerance(e.arg) / 100
        is Expr.Binary -> {
            val b = e.b
            if (e.op == '×' && b is Expr.Binary && b.op == '^' && (b.a as? Expr.Number)?.value == Rational.of(10)) {
                val exponent = eval(b.b).singleOrNull()?.double ?: 0.0
                roundingTolerance(e.a) * 10.0.pow(exponent)
            } else 0.0
        }
        else -> 0.0
    }

    // ---------------------------------------------------------------- análisis léxico y sintáctico
    private sealed interface Token {
        data class Num(val text: String) : Token
        data class Ident(val text: String) : Token
        data class Sym(val c: Char) : Token
    }

    private fun tokenize(s: String): List<Token> {
        val out = mutableListOf<Token>()
        var i = 0
        while (i < s.length) {
            val c = s[i]
            when {
                c.isWhitespace() -> i++
                c.isDigit() || c == '.' && i + 1 < s.length && s[i + 1].isDigit() -> {
                    val start = i
                    while (i < s.length && (s[i].isDigit() || s[i] == '.' && i + 1 < s.length && s[i + 1].isDigit())) i++
                    out += Token.Num(s.substring(start, i))
                }
                c.isLetter() && c != 'π' && c != '√' -> {
                    val start = i
                    while (i < s.length && s[i].isLetter() && s[i] != 'π') i++
                    out += Token.Ident(s.substring(start, i))
                }
                c in "+-×/^()!%,√π±" -> { out += Token.Sym(c); i++ }
                else -> throw IllegalArgumentException("símbolo no matemático: $c")
            }
        }
        return out
    }

    private class Parser(val t: List<Token>) {
        var i = 0

        fun parseAll(): Expr {
            require(t.isNotEmpty()) { "vacío" }
            val e = expr()
            require(i == t.size) { "sobra texto" }
            return e
        }

        private fun peek() = t.getOrNull(i)
        private fun isSym(c: Char) = (peek() as? Token.Sym)?.c == c
        private fun expect(c: Char) { require(isSym(c)) { "se esperaba $c" }; i++ }

        fun expr(): Expr {
            var e = term()
            while (isSym('+') || isSym('-') || isSym('±')) {
                val op = (t[i++] as Token.Sym).c
                e = Expr.Binary(op, e, term())
            }
            return e
        }

        private fun term(): Expr {
            var e = unary()
            while (true) {
                e = when {
                    isSym('×') || isSym('/') -> { val op = (t[i++] as Token.Sym).c; Expr.Binary(op, e, unary()) }
                    startsImplicitFactor() -> Expr.Binary('×', e, power())
                    else -> return e
                }
            }
        }

        /** Multiplicación implícita: 2x, 3(…), (…)(…), 4√5, 2π. */
        private fun startsImplicitFactor(): Boolean = when (val p = peek()) {
            is Token.Ident -> p.text.length == 1 && p.text[0] in VARIABLES || p.text in COUNTING && t.getOrNull(i + 1) == Token.Sym('(')
            is Token.Sym -> p.c == '(' || p.c == '√' || p.c == 'π'
            else -> false
        }

        private fun unary(): Expr = when {
            isSym('-') -> { i++; Expr.Neg(unary()) }
            isSym('+') -> { i++; unary() }
            else -> power()
        }

        private fun power(): Expr {
            val base = postfix()
            if (!isSym('^')) return base
            i++
            return Expr.Binary('^', base, unary())
        }

        private fun postfix(): Expr {
            var e = primary()
            while (isSym('!') || isSym('%')) {
                e = if ((t[i++] as Token.Sym).c == '!') Expr.Factorial(e) else Expr.Percent(e)
            }
            return e
        }

        private fun primary(): Expr {
            return when (val p = t.getOrNull(i++) ?: throw IllegalArgumentException("fin inesperado")) {
                is Token.Num -> Expr.Number(p.text, Rational.parse(p.text))
                is Token.Ident -> when {
                    p.text.length == 1 && p.text[0] in VARIABLES -> Expr.Variable(p.text[0])
                    p.text in COUNTING && isSym('(') -> {
                        i++
                        val n = expr()
                        expect(',')
                        val k = expr()
                        expect(')')
                        Expr.Counting(p.text[0], n, k)
                    }
                    else -> throw IllegalArgumentException("palabra: ${p.text}")
                }
                is Token.Sym -> when (p.c) {
                    '(' -> expr().also { expect(')') }
                    '√' -> Expr.Sqrt(postfix())
                    'π' -> Expr.Pi
                    else -> throw IllegalArgumentException("símbolo inesperado: ${p.c}")
                }
            }
        }
    }

    private val COUNTING = setOf("P", "C")
}
