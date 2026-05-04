import tkinter as tk
from tkinter import ttk
import math
from copy import deepcopy

root = None
method_var = None
canvas = None
canvas_matrix = None
canvas_cells = None
brush_var = None
brush_value_var = None
canvas_width = 100
canvas_height = 100
canvas_scale = 3
brush_size = 6


def make_empty_canvas_matrix():
    return [[0 for _ in range(canvas_width)] for _ in range(canvas_height)]


def draw_cell(x, y, value=1):
    if canvas is None or canvas_matrix is None:
        return
    if x < 0 or y < 0 or x >= canvas_width or y >= canvas_height:
        return
    canvas_matrix[y][x] = value
    color = "white" if value == 1 else "black"
    x0 = x * canvas_scale
    y0 = y * canvas_scale
    canvas_cells[y][x] = canvas.create_rectangle(
        x0,
        y0,
        x0 + canvas_scale,
        y0 + canvas_scale,
        outline=color,
        fill=color,
    )


def paint(event):
    size = int(brush_var.get()) if brush_var is not None else brush_size
    half = size // 2
    cell_x = event.x // canvas_scale
    cell_y = event.y // canvas_scale
    for dy in range(-half, half + 1):
        for dx in range(-half, half + 1):
            draw_cell(cell_x + dx, cell_y + dy, 1)


def clear_canvas():
    if canvas_matrix is None or canvas_cells is None:
        return
    for y in range(canvas_height):
        for x in range(canvas_width):
            canvas_matrix[y][x] = 0
            canvas_cells[y][x] = None
    if canvas is None:
        return
    canvas.delete("all")
    canvas.configure(bg="black")


def matrix_from_canvas():
    return deepcopy(canvas_matrix)


def sync_brush_label(*_args):
    if brush_var is None or brush_value_var is None:
        return
    brush_value_var.set(f"{int(float(brush_var.get()))} px")


def count_stars(matrix):
    def dfs(row, col, label):
        if row < 0 or row >= len(matrix) or col < 0 or col >= len(matrix[0]) or matrix[row][col] != 1:
            return
        matrix[row][col] = label
        dfs(row + 1, col, label)
        dfs(row - 1, col, label)
        dfs(row, col + 1, label)
        dfs(row, col - 1, label)

    label = 2
    for i in range(len(matrix)):
        for j in range(len(matrix[0])):
            if matrix[i][j] == 1:
                dfs(i, j, label)
                label += 1

    return matrix, label  # label = следующий после последнего


def count_stars_recursive(matrix):
    matrix_copy = deepcopy(matrix)
    marked, next_label = count_stars(matrix_copy)
    return marked, next_label


def count_stars_rowwise(matrix):
    matrix_copy = deepcopy(matrix)
    h = len(matrix_copy)
    w = len(matrix_copy[0]) if h else 0

    next_label = 2
    parent = {}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra = find(a)
        rb = find(b)
        if ra != rb:
            parent[rb] = ra

    for i in range(h):
        for j in range(w):
            if matrix_copy[i][j] != 1:
                continue

            left = matrix_copy[i][j - 1] if j > 0 else 0
            up = matrix_copy[i - 1][j] if i > 0 else 0

            left_label = left if left >= 2 else 0
            up_label = up if up >= 2 else 0

            if left_label == 0 and up_label == 0:
                matrix_copy[i][j] = next_label
                parent[next_label] = next_label
                next_label += 1
            elif left_label != 0 and up_label == 0:
                matrix_copy[i][j] = left_label
            elif left_label == 0 and up_label != 0:
                matrix_copy[i][j] = up_label
            else:
                matrix_copy[i][j] = min(left_label, up_label)
                union(left_label, up_label)

    for i in range(h):
        for j in range(w):
            if matrix_copy[i][j] >= 2:
                matrix_copy[i][j] = find(matrix_copy[i][j])

    mapping = {}
    cur = 2
    for i in range(h):
        for j in range(w):
            value = matrix_copy[i][j]
            if value >= 2 and value not in mapping:
                mapping[value] = cur
                cur += 1
    for i in range(h):
        for j in range(w):
            value = matrix_copy[i][j]
            if value >= 2:
                matrix_copy[i][j] = mapping[value]

    return matrix_copy, cur


def print_matrix(matrix, title):
    print(title)
    for row in matrix:
        print(" ".join(map(str, row)))


def print_object_parameters(marked, next_label):
    if next_label == 2:
        print("Объекты (белые области) не найдены.")
        return

    for label in range(2, next_label):
        s, kord, p, P, O = params(label, marked)
        print(f"Объект {label - 1}:")
        print(f"  Площадь: {s}")
        print(f"  Координаты центра масс: {kord}")
        print(f"  Периметр по граням: {p}")
        print(f"  Периметр с диагоналями: {P}")
        print(f"  Коэффициент округлости: {O}")


def params(obj, matrix):
    h = len(matrix)
    w = len(matrix[0]) if h else 0

    # Площадь + центр масс
    s = 0
    sum_i = 0
    sum_j = 0
    for i in range(h):
        for j in range(w):
            if matrix[i][j] == obj:
                s += 1
                # координаты "с 1" как в исходнике
                sum_i += i + 1
                sum_j += j + 1

    if s == 0:
        return 0, [0, 0], 0, 0.0, 0.0

    X = sum_i // s
    Y = sum_j // s
    kord = [X, Y]

    # Периметр по граням: считаем границы объект/фон по 4-соседям
    p = 0
    for i in range(h):
        for j in range(w):
            if matrix[i][j] != obj:
                continue
            if i == 0 or matrix[i - 1][j] != obj:
                p += 1
            if i == h - 1 or matrix[i + 1][j] != obj:
                p += 1
            if j == 0 or matrix[i][j - 1] != obj:
                p += 1
            if j == w - 1 or matrix[i][j + 1] != obj:
                p += 1

    # Поправка на диагонали (как идея из твоего кода)
    m = 0
    for i in range(h):
        for j in range(w):
            if matrix[i][j] != obj:
                continue
            up = i > 0 and matrix[i - 1][j] == obj
            down = i < h - 1 and matrix[i + 1][j] == obj
            left = j > 0 and matrix[i][j - 1] == obj
            right = j < w - 1 and matrix[i][j + 1] == obj

            if up and right:
                m += 1
            if up and left:
                m += 1
            if down and right:
                m += 1
            if down and left:
                m += 1

    P = p - 2 * m + m * math.sqrt(2)

    # Коэффициент округлости
    O = (P * P) / s

    return s, kord, p, P, O


def show_objects():
    matrix = matrix_from_canvas()
    method = method_var.get()

    if method == "recursive":
        marked, next_label = count_stars_recursive(matrix)
        print_matrix(marked, "Матрица после рекурсивной маркировки:")
    else:
        marked, next_label = count_stars_rowwise(matrix)
        print_matrix(marked, "Матрица после построчной маркировки:")

    print_object_parameters(marked, next_label)


def marke():
    """
    Совместимость с прошлой версией: запускает построчную маркировку.
    """
    matrix = matrix_from_canvas()
    marked, _ = count_stars_rowwise(matrix)
    print_matrix(marked, "Матрица после построчной маркировки:")


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Поиск параметров объектов")
    root.geometry("900x460")
    root.resizable(False, False)

    method_var = tk.StringVar(value="recursive")
    brush_var = tk.IntVar(value=6)
    brush_value_var = tk.StringVar(value="6 px")
    brush_var.trace_add("write", sync_brush_label)

    canvas_matrix = make_empty_canvas_matrix()
    canvas_cells = [[None for _ in range(canvas_width)] for _ in range(canvas_height)]

    style = ttk.Style()
    style.configure("TButton", padding=5, relief="raised")

    controls = ttk.Frame(root)
    controls.pack(pady=8, fill="x")

    ttk.Label(controls, text="Метод маркировки:").grid(row=0, column=0, columnspan=2, sticky="w", padx=8)
    ttk.Radiobutton(controls, text="Рекурсивный", variable=method_var, value="recursive").grid(row=1, column=0, sticky="w", padx=8)
    ttk.Radiobutton(controls, text="Построчный", variable=method_var, value="rowwise").grid(row=1, column=1, sticky="w", padx=8)
    ttk.Label(controls, text="Ширина кисти:").grid(row=2, column=0, sticky="w", padx=8, pady=(8, 0))
    ttk.Scale(controls, from_=1, to=30, orient="horizontal", variable=brush_var).grid(row=2, column=1, sticky="ew", padx=8, pady=(8, 0))
    ttk.Label(controls, textvariable=brush_value_var, width=6).grid(row=2, column=2, sticky="w", padx=(0, 8), pady=(8, 0))
    controls.columnconfigure(1, weight=1)

    board = ttk.Frame(root)
    board.pack(padx=10, pady=5, fill="x")

    canvas = tk.Canvas(
        board,
        width=canvas_width * canvas_scale,
        height=canvas_height * canvas_scale,
        bg="black",
        highlightthickness=1,
        highlightbackground="gray",
    )
    canvas.grid(row=0, column=0, rowspan=4, padx=(0, 14))
    canvas.bind("<B1-Motion>", paint)
    canvas.bind("<Button-1>", paint)

    ttk.Button(board, text="Обработать", command=show_objects).grid(row=0, column=1, sticky="ew", pady=(0, 6))
    ttk.Button(board, text="Показать маркировку", command=marke).grid(row=1, column=1, sticky="ew", pady=6)
    ttk.Button(board, text="Очистить", command=clear_canvas).grid(row=2, column=1, sticky="ew", pady=6)

    ttk.Label(board, text="ЛКМ: рисовать белые объекты\nПотом нажать 'Обработать'", justify="left").grid(row=3, column=1, sticky="w", pady=(10, 0))

    clear_canvas()

    root.mainloop()