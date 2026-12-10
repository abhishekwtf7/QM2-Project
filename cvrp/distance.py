"""Required integer EUC_2D edge distances."""
from math import floor, sqrt


def edge_distance(a: tuple[float, float], b: tuple[float, float]) -> int:
    return floor(sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) + 0.5)


def build_distance_matrix(instance):
    nodes = tuple(instance.coordinates)
    idx = {node: i for i, node in enumerate(nodes)}
    n = len(nodes)
    matrix = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            d = edge_distance(instance.coordinates[nodes[i]], instance.coordinates[nodes[j]])
            matrix[i][j] = matrix[j][i] = d
    return nodes, idx, matrix
