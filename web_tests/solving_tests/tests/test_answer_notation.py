from django.test import SimpleTestCase

from logic_of_expression.check_sympy_expr import CheckAnswer


class AnswerNotationTests(SimpleTestCase):
    def test_russian_trigonometric_names_are_equivalent(self):
        pairs = (('tg', 'tan'), ('ctg', 'cot'), ('arctg', 'arctan'), ('arcctg', 'arccot'))
        for alias, canonical in pairs:
            reference = rf'\{canonical}\left(x\right)'
            for alternative in (f'{alias}(x)', rf'\{alias}(x)', rf'\operatorname{{{alias}}}(x)'):
                with self.subTest(alternative=alternative):
                    for expected, submitted in ((reference, alternative), (alternative, reference)):
                        self.assertEqual(CheckAnswer(expected, submitted, False, type_ans=3).compare_answer(), 1)
                    self.assertEqual(CheckAnswer(reference, alternative.replace('(x)', '(2x)'),
                                                 False, type_ans=3).compare_answer(), 0)

    def test_scalar_tolerance_and_decimal_comma(self):
        cases = (
            ('0.5', '0,5', 0, 1),
            ('0.5', '0{,}5', 0, 1),
            ('0.5', r'\frac{1}{2}', 0, 1),
            ('1.2', '1.1', 0.1, 0),
            ('1.2', '1.1000001', 0.1, 1),
            ('1.2', '1.0999999', 0.1, 0),
        )
        for expected, submitted, tolerance, result in cases:
            with self.subTest(submitted=submitted):
                self.assertEqual(
                    CheckAnswer(expected, submitted, False, eps=tolerance, type_ans=1).compare_answer(),
                    result,
                )

    def test_symbolic_equivalence_and_constant_error(self):
        cases = (
            (r'\sin^{2}(x)+\cos^{2}(x)', '1', 0, 1),
            ('(x+1)^2', 'x^2+2x+1', 0, 1),
            ('x+1.2', 'x+1.1000001', 0.1, 1),
            ('x+1.2', 'x+1.1', 0.1, 0),
            ('x', '1.01x', 0.1, 0),
        )
        for expected, submitted, tolerance, result in cases:
            with self.subTest(submitted=submitted):
                self.assertEqual(
                    CheckAnswer(expected, submitted, False, eps=tolerance, type_ans=3).compare_answer(),
                    result,
                )

    def test_matrix_tolerance_uses_exact_boundary_and_selected_norm(self):
        expected = r'\begin{pmatrix}1&0\\0&0\end{pmatrix}'
        cases = (
            (r'\begin{pmatrix}1.1&0\\0&0\end{pmatrix}', 1, True),
            (r'\begin{pmatrix}1.1000000000000001&0\\0&0\end{pmatrix}', 1, False),
            (r'\begin{pmatrix}1.08&0.08\\0&0\end{pmatrix}', 1, False),
            (r'\begin{pmatrix}1.08&0.08\\0&0\end{pmatrix}', 2, True),
            (r'\begin{pmatrix}1.08&0.08\\0&0\end{pmatrix}', 3, False),
        )
        for submitted, norm, result in cases:
            with self.subTest(submitted=submitted, norm=norm):
                self.assertEqual(
                    CheckAnswer(expected, submitted, False, eps=0.1,
                                type_ans=4, type_norm=norm).compare_answer(),
                    result,
                )
