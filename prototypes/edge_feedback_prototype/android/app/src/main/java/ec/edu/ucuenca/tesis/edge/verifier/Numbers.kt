package ec.edu.ucuenca.tesis.edge.verifier

import java.math.BigDecimal
import java.math.BigInteger
import java.math.MathContext
import kotlin.math.abs
import kotlin.math.max

/** Racional exacto: fracción irreducible con denominador positivo (ADR-013: aritmética sin redondeo). */
class Rational private constructor(val num: BigInteger, val den: BigInteger) {
    operator fun plus(o: Rational) = of(num * o.den + o.num * den, den * o.den)
    operator fun minus(o: Rational) = of(num * o.den - o.num * den, den * o.den)
    operator fun times(o: Rational) = of(num * o.num, den * o.den)
    operator fun div(o: Rational) = of(num * o.den, den * o.num)
    operator fun unaryMinus() = Rational(-num, den)

    val isZero get() = num.signum() == 0
    val isInteger get() = den == BigInteger.ONE

    fun pow(e: Int): Rational = if (e >= 0) of(num.pow(e), den.pow(e)) else of(den.pow(-e), num.pow(-e))

    /** Raíz cuadrada exacta, o null si no es un cuadrado perfecto. */
    fun sqrtExact(): Rational? {
        if (num.signum() < 0) return null
        val a = isqrt(num)
        val b = isqrt(den)
        return if (a * a == num && b * b == den) of(a, b) else null
    }

    fun toDouble(): Double = BigDecimal(num).divide(BigDecimal(den), MathContext.DECIMAL64).toDouble()

    override fun equals(other: Any?) = other is Rational && num == other.num && den == other.den
    override fun hashCode() = 31 * num.hashCode() + den.hashCode()
    override fun toString() = if (isInteger) "$num" else "$num/$den"

    companion object {
        fun of(n: Long, d: Long = 1): Rational = of(BigInteger.valueOf(n), BigInteger.valueOf(d))

        fun of(n: BigInteger, d: BigInteger = BigInteger.ONE): Rational {
            if (d.signum() == 0) throw ArithmeticException("división entre cero")
            val g = n.gcd(d).takeIf { it.signum() != 0 } ?: BigInteger.ONE
            val s = if (d.signum() < 0) BigInteger.ONE.negate() else BigInteger.ONE
            return Rational(n / g * s, d / g * s)
        }

        /** "0.875" → 7/8 (el texto del estudiante, sin pasar por Double). */
        fun parse(decimal: String): Rational {
            val bd = BigDecimal(decimal)
            return if (bd.scale() <= 0) of(bd.toBigIntegerExact()) else of(bd.unscaledValue(), BigInteger.TEN.pow(bd.scale()))
        }

        /** Raíz entera por Newton (BigInteger.sqrt requiere Java 9 y no está en todas las versiones de Android). */
        private fun isqrt(n: BigInteger): BigInteger {
            if (n.signum() <= 0) return BigInteger.ZERO
            var x = BigInteger.ONE.shiftLeft(n.bitLength() / 2 + 1)
            while (true) {
                val y = (x + n / x).shiftRight(1)
                if (y >= x) return x
                x = y
            }
        }
    }
}

/** Valor de una expresión: exacto mientras no intervengan π ni raíces no exactas. */
sealed interface Num {
    val double: Double

    data class Exact(val r: Rational) : Num {
        override val double get() = r.toDouble()
    }

    data class Approx(override val double: Double) : Num {
        init {
            if (double.isNaN() || double.isInfinite()) throw ArithmeticException("valor no finito")
        }
    }

    companion object {
        fun of(n: Long) = Exact(Rational.of(n))
    }
}

private fun exact(a: Num, b: Num) = a is Num.Exact && b is Num.Exact

operator fun Num.plus(o: Num): Num = if (exact(this, o)) Num.Exact((this as Num.Exact).r + (o as Num.Exact).r) else Num.Approx(double + o.double)
operator fun Num.minus(o: Num): Num = if (exact(this, o)) Num.Exact((this as Num.Exact).r - (o as Num.Exact).r) else Num.Approx(double - o.double)
operator fun Num.times(o: Num): Num = if (exact(this, o)) Num.Exact((this as Num.Exact).r * (o as Num.Exact).r) else Num.Approx(double * o.double)
operator fun Num.unaryMinus(): Num = if (this is Num.Exact) Num.Exact(-r) else Num.Approx(-double)

operator fun Num.div(o: Num): Num {
    if (o is Num.Exact && o.r.isZero || abs(o.double) < 1e-300) throw ArithmeticException("división entre cero")
    return if (exact(this, o)) Num.Exact((this as Num.Exact).r / (o as Num.Exact).r) else Num.Approx(double / o.double)
}

fun Num.pow(e: Num): Num {
    if (this is Num.Exact && e is Num.Exact && e.r.isInteger && e.r.num.abs() <= BigInteger.valueOf(64)) {
        if (r.isZero && e.r.num.signum() < 0) throw ArithmeticException("división entre cero")
        return Num.Exact(r.pow(e.r.num.toInt()))
    }
    return Num.Approx(Math.pow(double, e.double))
}

fun Num.sqrt(): Num {
    if (double < 0) throw ArithmeticException("raíz de un negativo")
    if (this is Num.Exact) r.sqrtExact()?.let { return Num.Exact(it) }
    return Num.Approx(kotlin.math.sqrt(double))
}

private fun Num.smallInt(): Int {
    if (this !is Num.Exact || !r.isInteger || r.num.signum() < 0 || r.num > BigInteger.valueOf(100)) {
        throw ArithmeticException("se esperaba un entero entre 0 y 100")
    }
    return r.num.toInt()
}

private fun fallingFactorial(n: Int, k: Int): BigInteger =
    (0 until k).fold(BigInteger.ONE) { acc, i -> acc * BigInteger.valueOf((n - i).toLong()) }

fun Num.factorial(): Num = smallInt().let { Num.Exact(Rational.of(fallingFactorial(it, it))) }

/** P(n, k): variaciones sin repetición. */
fun permutations(n: Num, k: Num): Num {
    val (a, b) = n.smallInt() to k.smallInt()
    if (b > a) throw ArithmeticException("k > n")
    return Num.Exact(Rational.of(fallingFactorial(a, b)))
}

/** C(n, k): combinaciones. */
fun combinations(n: Num, k: Num): Num {
    val p = permutations(n, k) as Num.Exact
    return Num.Exact(p.r / Rational.of(fallingFactorial(k.smallInt(), k.smallInt())))
}

/**
 * Igualdad de dos valores. Sin tolerancia y con ambos exactos, la comparación es exacta; si no, se acepta la
 * tolerancia dada (redondeo del estudiante) más un margen relativo de 1e-9 para el error de punto flotante.
 */
fun sameValue(a: Num, b: Num, tolerance: Double = 0.0): Boolean =
    if (a is Num.Exact && b is Num.Exact && tolerance == 0.0) a.r == b.r
    else abs(a.double - b.double) <= tolerance + 1e-9 * max(1.0, max(abs(a.double), abs(b.double)))
