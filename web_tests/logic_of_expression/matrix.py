import math
import re
from fractions import Fraction

import numpy as np


def empty_matrix_template(answer):
    """Build an empty MathLive matrix with the same dimensions as the answer."""
    try:
        matrix = MasterMatrix('', answer, answer).tex_to_np(answer)
    except (ValueError, TypeError, KeyError, ZeroDivisionError, OverflowError):
        return ''
    rows, columns = matrix.shape
    placeholder_row = ' & '.join(r'\placeholder{}' for _ in range(columns))
    body = r' \\ '.join(placeholder_row for _ in range(rows))
    return rf'\begin{{pmatrix}}{body}\end{{pmatrix}}'


class MasterMatrix:
    def __init__(self, all_expr, ans_r, ans_s, type_norm='', eps=0):
        self.all_expr = all_expr
        self.ans_r = ans_r
        self.ans_s = ans_s
        code = getattr(type_norm, 'type_code', type_norm)
        self.norm = {1: 'frobenius', 2: 'one', 3: 'inf', '': 'frobenius'}.get(code, code)
        self.eps = Fraction(str(eps or 0))

    @staticmethod
    def _decimal(value):
        # Keep the original finite float range while comparing ordinary decimals exactly.
        approximate = float(value)
        if not math.isfinite(approximate):
            raise ValueError('Matrix entries must be finite')
        return Fraction(value) if approximate else Fraction(0)

    @classmethod
    def _number(cls, cell):
        cell = re.sub(r'\\[,;!]|\\(?:quad|qquad)\b|\s+', '', cell)
        fraction = re.fullmatch(r'([+-]?)\\(?:d?frac)\{([^{}]+)\}\{([^{}]+)\}', cell)
        if fraction:
            sign, numerator, denominator = fraction.groups()
            return (-1 if sign == '-' else 1) * cls._decimal(numerator) / cls._decimal(denominator)
        return cls._decimal(cell)

    def tex_to_np(self, expr):
        match = re.search(
            r'\\begin\{(matrix|pmatrix|bmatrix|Bmatrix|vmatrix|Vmatrix|smallmatrix|array)\}'
            r'(.*?)\\end\{\1\}', expr, re.DOTALL,
        )
        if not match:
            raise ValueError('Matrix environment is missing')
        body = match.group(2).strip()
        if match.group(1) == 'array':
            body = re.sub(r'^\{[clr| ]+\}', '', body).strip()
        rows = re.split(r'\\\\(?:\[[^\]]*\])?', body)
        if rows and not rows[-1].strip():
            rows.pop()
        values = [[self._number(cell) for cell in row.split('&')] for row in rows]
        if not values or not values[0] or any(len(row) != len(values[0]) for row in values):
            raise ValueError('Matrix rows must have equal length')
        return np.array(values, dtype=object)

    def get_result(self):
        try:
            right = self.tex_to_np(self.ans_r)
            student = self.tex_to_np(self.ans_s)
            if right.shape != student.shape:
                return False
            if self.eps == 0:
                return bool(np.array_equal(right, student))
            difference = abs(right - student)
            if self.norm == 'frobenius':
                squared_distance = sum(value ** 2 for value in difference.flat)
                return squared_distance <= self.eps ** 2
            axis = {'one': 0, 'inf': 1}[self.norm]
            return max(difference.sum(axis=axis)) <= self.eps
        except (ValueError, TypeError, KeyError, ZeroDivisionError, OverflowError):
            return False
