#!/usr/bin/env python3
"""
Conversor de saves GBA: gpSP (.sav) → VBAnext (.eps)

Baseado no formato documentado em gbaconv.c do repositório libretro/vba-next.

O VBAnext usa um arquivo composto de 0x22000 bytes (139264 bytes) com layout:
  - SRAM    (0x8000):  dados nos primeiros 0x8000 bytes, resto 0xFF
  - Flash64K(0x10000): dados nos primeiros 0x10000 bytes, resto 0xFF
  - Flash128K(0x20000):dados nos primeiros 0x20000 bytes, 0x2000 de 0xFF
  - EEPROM 512B:       0x20000 de 0xFF, depois 512 bytes de dados, resto 0xFF
  - EEPROM 8K (0x2000):0x20000 de 0xFF, depois 0x2000 bytes de dados

O gpSP salva apenas os bytes de dados raw (sem padding).
"""

import sys
import os
import struct

# Tamanho total do arquivo VBAnext (.eps / .srm)
SRM_SIZE = 0x20000 + 0x2000  # 139264 bytes

SAVE_TYPES = {
    512:     "EEPROM 4Kbit (512 bytes)",
    0x2000:  "EEPROM 64Kbit (8 KB)",
    0x8000:  "SRAM (32 KB)",
    0x10000: "Flash 512Kbit (64 KB)",
    0x20000: "Flash 1Mbit (128 KB)",
}


def detect_save_type(data: bytes) -> str:
    size = len(data)
    return SAVE_TYPES.get(size, f"Desconhecido ({size} bytes)")


def sav_to_eps(data: bytes) -> bytes:
    """
    Converte dados raw do gpSP (.sav) para o formato composto VBAnext (.eps).
    Retorna os 139264 bytes no formato esperado pelo VBAnext.
    """
    size = len(data)
    buf = bytearray(b'\xff' * SRM_SIZE)

    if size == 512:
        # EEPROM 4Kbit: começa em 0x20000
        buf[0x20000:0x20000 + 512] = data
    elif size == 0x2000:
        # EEPROM 64Kbit: começa em 0x20000
        buf[0x20000:0x20000 + 0x2000] = data
    elif size == 0x8000:
        # SRAM 32KB: começa em 0x00000
        buf[0:0x8000] = data
    elif size == 0x10000:
        # Flash 512Kbit (64KB): começa em 0x00000
        buf[0:0x10000] = data
    elif size == 0x20000:
        # Flash 1Mbit (128KB): começa em 0x00000
        buf[0:0x20000] = data
    else:
        raise ValueError(
            f"Tamanho de save não reconhecido: {size} bytes.\n"
            f"Tamanhos suportados: 512, 8192, 32768, 65536, 131072"
        )

    return bytes(buf)


def main():
    if len(sys.argv) < 2:
        # Se não passar argumento, usa o .sav da pasta ZELDA automaticamente
        default_sav = os.path.join(
            os.path.dirname(__file__),
            "Legend of Zelda, The - The Minish Cap (USA).sav"
        )
        if os.path.exists(default_sav):
            input_path = default_sav
        else:
            print("Uso: python sav_to_eps.py <arquivo.sav> [saida.eps]")
            print("  ou: python sav_to_eps.py  (converte o .sav da pasta automaticamente)")
            sys.exit(1)
    else:
        input_path = sys.argv[1]

    # Determina o caminho de saída
    if len(sys.argv) >= 3:
        output_path = sys.argv[2]
    else:
        base = os.path.splitext(input_path)[0]
        output_path = base + ".eps"

    # Lê o arquivo de entrada
    if not os.path.exists(input_path):
        print(f"Erro: arquivo não encontrado: {input_path}")
        sys.exit(1)

    with open(input_path, "rb") as f:
        sav_data = f.read()

    save_type = detect_save_type(sav_data)
    print(f"Arquivo de entrada : {input_path}")
    print(f"Tamanho            : {len(sav_data)} bytes")
    print(f"Tipo detectado     : {save_type}")

    # Converte para o formato VBAnext
    try:
        eps_data = sav_to_eps(sav_data)
    except ValueError as e:
        print(f"Erro na conversão: {e}")
        sys.exit(1)

    # Salva o arquivo de saída
    with open(output_path, "wb") as f:
        f.write(eps_data)

    print(f"Arquivo de saída   : {output_path}")
    print(f"Tamanho da saída   : {len(eps_data)} bytes")
    print("Conversão concluída com sucesso!")


if __name__ == "__main__":
    main()
