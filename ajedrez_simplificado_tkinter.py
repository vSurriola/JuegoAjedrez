import tkinter as tk
from tkinter import messagebox
import chess
import time
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import random, datetime, csv

# ===============================
# CONFIGURACIÓN INICIAL
# ===============================
INF = 999999
board = chess.Board()

captured_white = []  # Piezas blancas capturadas (por negras)
captured_black = []  # Piezas negras capturadas (por blancas)

# ===============================
# MAPA DE SÍMBOLOS UNICODE
# ===============================
PIECE_UNICODE = {
    'P': '♙', 'N': '♘', 'B': '♗', 'R': '♖', 'Q': '♕', 'K': '♔',
    'p': '♟', 'n': '♞', 'b': '♝', 'r': '♜', 'q': '♛', 'k': '♚'
}

# ===============================
# FUNCIÓN DE EVALUACIÓN
# ===============================
def evaluate_board(board: chess.Board) -> int:
    if board.is_checkmate():
        return -INF if board.turn == chess.WHITE else INF
    if board.is_stalemate() or board.is_insufficient_material():
        return 0

    piece_values = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
                    chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 1000}
    value = 0
    for piece_type in piece_values:
        value += len(board.pieces(piece_type, chess.WHITE)) * piece_values[piece_type]
        value -= len(board.pieces(piece_type, chess.BLACK)) * piece_values[piece_type]
    return value

# ===============================
# NEGAMAX CON PODA ALFA-BETA
# ===============================
def negamax_alpha_beta(board: chess.Board, depth: int, alpha: int, beta: int):
    if depth == 0 or board.is_game_over():
        val = evaluate_board(board)
        return (val if board.turn == chess.WHITE else -val), None

    max_eval = -INF
    best_move = None

    for move in board.legal_moves:
        board.push(move)
        eval_score, _ = negamax_alpha_beta(board, depth - 1, -beta, -alpha)
        board.pop()

        eval_score = -eval_score

        if eval_score > max_eval:
            max_eval = eval_score
            best_move = move

        alpha = max(alpha, eval_score)
        if alpha >= beta:
            break

    return max_eval, best_move

# ===============================
# INTERFAZ VISUAL CON TKINTER
# ===============================
window = tk.Tk()
window.title("Ajedrez Simplificado - IA vs Jugador")

square_size = 64
canvas = tk.Canvas(window, width=8*square_size, height=8*square_size, bg="white")
canvas.grid(row=0, column=1, rowspan=8)

# Marcos laterales para las piezas capturadas
left_frame = tk.Frame(window, bg="#EEE")
left_frame.grid(row=0, column=0, rowspan=8, sticky="ns")

right_frame = tk.Frame(window, bg="#EEE")
right_frame.grid(row=0, column=2, rowspan=8, sticky="ns")

# Etiquetas de texto
tk.Label(left_frame, text="Piezas capturadas por Negras", bg="#EEE").pack(pady=5)
tk.Label(right_frame, text="Piezas capturadas por Blancas", bg="#EEE").pack(pady=5)

captured_white_label = tk.Label(left_frame, text="", bg="#EEE", font=("Arial", 20))
captured_white_label.pack()

captured_black_label = tk.Label(right_frame, text="", bg="#EEE", font=("Arial", 20))
captured_black_label.pack()

selected_square = None

# ===============================
# ACTUALIZAR PIEZAS CAPTURADAS
# ===============================
def update_captured_pieces():
    """Actualiza los indicadores visuales de piezas capturadas."""
    captured_white_label.config(
        text=" ".join([PIECE_UNICODE[s] for s in captured_white])
    )
    captured_black_label.config(
        text=" ".join([PIECE_UNICODE[s] for s in captured_black])
    )

# ===============================
# DIBUJAR TABLERO Y PIEZAS
# ===============================
def draw_board():
    canvas.delete("all")
    for row in range(8):
        for col in range(8):
            color = "#EEEED2" if (row + col) % 2 == 0 else "#769656"
            x1, y1 = col * square_size, row * square_size
            x2, y2 = x1 + square_size, y1 + square_size
            canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline=color)

            piece = board.piece_at(chess.square(col, 7 - row))
            if piece:
                symbol = PIECE_UNICODE[piece.symbol()]
                color_text = "black" if piece.color == chess.BLACK else "white"
                canvas.create_text(x1 + square_size/2, y1 + square_size/2,
                                   text=symbol, fill=color_text, font=("Arial", 36))
    update_captured_pieces()

# ===============================
# DETECTAR Y GUARDAR CAPTURAS
# ===============================
def handle_capture(move):
    """Detecta si una pieza fue capturada y la agrega a la lista correspondiente."""
    target_piece = board.piece_at(move.to_square)
    if target_piece:
        symbol = target_piece.symbol()
        if target_piece.color == chess.WHITE:
            captured_white.append(symbol)
        else:
            captured_black.append(symbol)

# ===============================
# MOVIMIENTO HUMANO + RESPUESTA IA
# ===============================
def on_square_click(event):
    global selected_square
    col = event.x // square_size
    row = event.y // square_size
    square = chess.square(col, 7 - row)

    if selected_square is None:
        piece = board.piece_at(square)
        if piece and piece.color == chess.WHITE:
            selected_square = square
    else:
        move = chess.Move(selected_square, square)
        if move in board.legal_moves:
            # Detectar captura antes del movimiento
            target_piece = board.piece_at(move.to_square)
            if target_piece:
                handle_capture(move)

            board.push(move)
            draw_board()

            if board.is_game_over():
                show_winner()
                return

            window.after(500, ai_move)
        selected_square = None

def ai_move():
    start_time = time.time()
    _, best_move = negamax_alpha_beta(board, depth=3, alpha=-INF, beta=INF)
    elapsed = time.time() - start_time

    if best_move:
        # Detectar captura de IA
        target_piece = board.piece_at(best_move.to_square)
        if target_piece:
            handle_capture(best_move)

        board.push(best_move)
        draw_board()
        print(f"IA jugó {best_move} en {elapsed:.2f} s")

    if board.is_game_over():
        show_winner()

def show_winner():
    result = "Empate"
    if board.is_checkmate():
        result = "Negras ganan" if board.turn == chess.WHITE else "Blancas ganan"
    messagebox.showinfo("Fin de la partida", f"Resultado: {result}")

# ===============================
# TORNEO IA VS IA Y EXPORTACIÓN
# ===============================
def run_tournament():
    results = []
    for i in range(1, 6):
        temp_board = chess.Board()
        start = time.time()
        moves = 0
        while not temp_board.is_game_over() and moves < 50:
            _, move = negamax_alpha_beta(temp_board, 2, -INF, INF)
            temp_board.push(move)
            moves += 1
        elapsed = round(time.time() - start, 2)
        result = temp_board.result()
        results.append([i, result, elapsed])

    with open("resultados_torneo.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Partida", "Resultado", "Tiempo total (s)"])
        writer.writerows(results)

    pdf_path = "resultados_torneo.pdf"
    doc = SimpleDocTemplate(pdf_path, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = [Paragraph("<b>Resultados del Torneo IA vs IA</b>", styles["Title"]), Spacer(1, 12)]

    data = [["Partida", "Resultado", "Tiempo (s)"]] + results
    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.grey),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('GRID', (0,0), (-1,-1), 1, colors.black)
    ]))
    elements.append(table)
    doc.build(elements)

    messagebox.showinfo("Torneo completado", f"Resultados guardados en {pdf_path} y CSV.")

# ===============================
# MENÚ Y EVENTOS
# ===============================
menu_frame = tk.Frame(window)
menu_frame.grid(row=8, column=0, columnspan=3, pady=10)

def restart_game():
    global captured_white, captured_black
    board.reset()
    captured_white.clear()
    captured_black.clear()
    draw_board()

tk.Button(menu_frame, text="Reiniciar", command=restart_game).pack(side=tk.LEFT, padx=5)
tk.Button(menu_frame, text="Torneo IA vs IA", command=run_tournament).pack(side=tk.LEFT, padx=5)

canvas.bind("<Button-1>", on_square_click)

draw_board()
window.mainloop()
