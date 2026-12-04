import math
from dataclasses import dataclass


@dataclass(frozen=True)
class FloatFormat:
    exponent_bits: int
    mantissa_bits: int
    padding_bits: int = 0
    finite_only: bool = False

    @property
    def bias(self) -> int:
        return (1 << (self.exponent_bits - 1)) - 1

    @property
    def total_bits(self) -> int:
        return (
            1
            + self.exponent_bits
            + self.mantissa_bits
            + self.padding_bits
        )

    @property
    def max_exponent(self) -> int:
        return (1 << self.exponent_bits) - 1

    @property
    def max_mantissa(self) -> int:
        return (1 << self.mantissa_bits) - 1

    def pack(self, sign: int, exponent: int, mantissa: int) -> int:
        return (
                (sign << (self.exponent_bits + self.mantissa_bits))
                | (exponent << self.mantissa_bits)
                | mantissa
        ) << self.padding_bits

    def encode(self, value: float) -> int:
        sign = int(math.copysign(1.0, value) < 0)
        value = abs(value)

        m = self.mantissa_bits
        bias = self.bias
        max_exp = self.max_exponent
        max_mant = self.max_mantissa

        # NaN
        if math.isnan(value):
            return self.pack(sign, max_exp, max_mant)

        # Infinity
        if math.isinf(value):
            return self.pack(
                sign, max_exp,
                max_mant if self.finite_only else 0
            )

        # Zero
        if value == 0:
            return self.pack(sign, 0, 0)

        # Separate the fraction and exponent
        fraction, exponent = math.frexp(value)

        fraction *= 2
        exponent -= 1

        stored_exp = exponent + bias

        if stored_exp <= 0:
            # Subnormal numbers
            mantissa = round(math.ldexp(value, bias - 1 + m))
            stored_exp = 0
        else:
            # Normal numbers
            mantissa = round((fraction - 1) * (1 << m))

        # Handle rounding into the next exponent
        if mantissa >= (1 << m):
            mantissa = 0
            stored_exp += 1

        # Handle overflow
        if self.finite_only:
            if (stored_exp > max_exp or (
                    stored_exp == max_exp and mantissa == max_mant
                )
            ):
                return self.pack(sign, max_exp, max_mant)
        elif stored_exp >= max_exp:
            return self.pack(sign, max_exp, 0)

        return self.pack(sign, stored_exp, mantissa)

    def decode(self, word: int) -> float:
        if not 0 <= word < (1 << self.total_bits):
            raise ValueError("Bit pattern out of range")

        word >>= self.padding_bits

        m = self.mantissa_bits

        sign = word >> (self.exponent_bits + m)
        exponent = (word >> m) & self.max_exponent
        mantissa = word & self.max_mantissa

        # Special values
        if exponent == self.max_exponent:
            if self.finite_only:
                if mantissa == self.max_mantissa:
                    return math.nan
            else:
                if mantissa == 0:
                    return -math.inf if sign else math.inf
                return math.nan

        if exponent == 0:
            # Zero or subnormal
            value = math.ldexp(mantissa / (1 << m), 1 - self.bias,)
        else:
            # Normal number
            value = math.ldexp(1 + mantissa / (1 << m), exponent - self.bias,)

        return -value if sign else value


FP64 = FloatFormat(11, 52)
FP32 = FloatFormat(8, 23)
TF32 = FloatFormat(8, 10, padding_bits=13)
BF16 = FloatFormat(8, 7)
FP16 = FloatFormat(5, 10)

FP8_E5M2 = FloatFormat(5, 2)
FP8_E4M3FN = FloatFormat(4, 3, finite_only=True)

fp64 = FP64.encode
fp32 = FP32.encode
tf32 = TF32.encode
bf16 = BF16.encode
fp16 = FP16.encode
fp8_e5m2 = FP8_E5M2.encode
fp8_e4m3fn = FP8_E4M3FN.encode

