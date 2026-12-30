"""Pruebas de las herramientas exploratorias del PC (sin modelo): pc_banco_litertlm, simular_cache_sistema y
comparar_comentarios_t1h."""
import unittest

import comparar_comentarios_t1h as cc
import pc_banco_litertlm as pc
import simular_cache_sistema as sc


class CompletarVeredicto(unittest.TestCase):
    def test_igual_que_output_grammar(self):
        self.assertEqual('{"pasos":[{"calc":"a","ok":true}],"comentario":"c","veredicto":"correcto"}',
                         pc.completar_veredicto("pasos:2", '{"pasos":[{"calc":"a","ok":true}],"comentario":"c"}'))
        self.assertTrue(pc.completar_veredicto("pasos:2", '{"pasos":[{"calc":"a","ok":false}],"comentario":"c"}')
                        .endswith('"veredicto":"incorrecto"}'))
        mezcla = '{"pasos":[{"calc":"a","ok":true},{"calc":"b","ok":false}],"comentario":"c"}'
        self.assertTrue(pc.completar_veredicto("preguntas:2", mezcla).endswith('"parcialmente_correcto"}'))
        self.assertEqual('{"pasos":[', pc.completar_veredicto("pasos:1", '{"pasos":['))  # incompleta: sin cambios


class ClavesDelModo(unittest.TestCase):
    CAB = {"version_prompt_t1": "v9", **{f"version_prompt_t1h_{v}": f"v9+t1h_comentario_{v}" for v in ("v1", "v2", "v4", "v5", "v6", "v7", "v8")},
           **{f"instruccion_comentario_{v}": f"instr {v}" for v in ("v1", "v2", "v4", "v5", "v6", "v7", "v8")}}

    def test_cada_modo_usa_su_version(self):
        self.assertEqual(("v9", None, None), pc.claves(self.CAB, "t1"))
        for v in ("v1", "v2", "v4", "v5", "v6", "v7", "v8"):
            self.assertEqual((f"v9+t1h_comentario_{v}", f"instr {v}", f"turno_comentario_{v}"), pc.claves(self.CAB, f"t1h_{v}"))
        self.assertEqual(("t1h_v1", "t1h_v2", "t1h_v4", "t1h_v5", "t1h_v6", "t1h_v7", "t1h_v8"), pc.VERSIONES_T1H)


class CacheDeSistema(unittest.TestCase):
    def test_un_espacio_relee_en_cada_cambio(self):
        seq = ["T1", "comentario", "comentario", "T1", "comentario"]
        self.assertEqual([True, True, False, True, True], sc.relecturas(seq, 1))
        self.assertEqual([True, True, False, False, False], sc.relecturas(seq, 2))

    def test_instruccion_de_cada_fila(self):
        self.assertEqual("T1", sc.instruccion({"es_warmup": "true", "modo_t1": ""}))
        self.assertIsNone(sc.instruccion({"es_warmup": "false", "modo_t1": "T1-H_sin_slm"}))
        self.assertEqual("comentario", sc.instruccion({"es_warmup": "false", "modo_t1": "T1-H_comentario"}))
        self.assertEqual("T1", sc.instruccion({"es_warmup": "false", "modo_t1": "T1-H_respaldo_T1"}))


class IndicadoresDelComentario(unittest.TestCase):
    def test_numeros_ajenos_y_paso(self):
        fila = {"comentario": "El error está en el paso 2: 7 × 1.6 da 11.20, no 10.2; el factor es 1,5.",
                "turno_enviado": "Paso con error (2): 7 × 1.6 = 10.2 cm\nRespuesta correcta: 11.2 cm",
                "paso_error_verificador": "2"}
        i = cc.indicadores(fila)
        self.assertEqual(["1.5"], i["ajenos"])  # 11.20 = 11.2 y 1,5 = 1.5
        self.assertTrue(i["nombra_paso"])
        self.assertFalse(i["eco"])

    def test_pregunta_y_eco(self):
        self.assertTrue(cc.nombra_paso("En la pregunta b el coseno es 0.8", "b"))
        self.assertFalse(cc.nombra_paso("El coseno es 0.8", "b"))
        self.assertTrue(cc.indicadores({"comentario": "Bien. Usa solo los números del ejercicio.", "turno_enviado": "",
                                        "paso_error_verificador": "1"})["eco"])


if __name__ == "__main__":
    unittest.main()
