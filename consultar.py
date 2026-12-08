import argparse
import sqlite3
from contextlib import closing
from pathlib import Path


def main(argv=None):
    parser = argparse.ArgumentParser(description="Consulta tickets sin modificar la base.")
    parser.add_argument("--db", type=Path, default=Path("netops.db"), help="Ruta a la base de tickets.")
    parser.add_argument("--estado", choices=["Abierto", "Cerrado"], help="Limita la consulta a ese estado.")
    args = parser.parse_args(argv)

    consulta = "SELECT id, sede, tipo, latencia_ms, prioridad, estado FROM tickets"
    parametros = ()
    if args.estado:
        consulta += " WHERE estado = ?"
        parametros = (args.estado,)

    try:
        with closing(sqlite3.connect(args.db.resolve().as_uri() + "?mode=ro", uri=True)) as conexion:
            tickets = conexion.execute(consulta + " ORDER BY id", parametros).fetchall()
    except sqlite3.Error as error:
        parser.exit(1, f"No se pudo consultar {args.db}: {error}. Revisa la ruta o ejecuta primero cliente.py.\n")

    for ticket in tickets:
        print(ticket)
    if tickets:
        promedio = sum(ticket[3] for ticket in tickets) / len(tickets)
        print(f"Latencia promedio: {promedio:.2f} ms")
    else:
        print("Latencia promedio: sin datos")
    print(f"Cantidad de tickets: {len(tickets)}")


if __name__ == "__main__":
    main()
