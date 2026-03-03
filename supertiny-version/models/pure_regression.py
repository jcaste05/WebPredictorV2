"""
Pure Python linear regression implementation - no numpy/pandas/sklearn required.
Uses normal equations solved via Gaussian elimination.
"""
import math
from typing import List, Dict, Tuple, Optional


def _mean(values: List[float]) -> float:
    if not values:
        return 0.0
    return sum(values) / len(values)


def _dot(a: List[float], b: List[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def _transpose(matrix: List[List[float]]) -> List[List[float]]:
    if not matrix:
        return []
    rows, cols = len(matrix), len(matrix[0])
    return [[matrix[r][c] for r in range(rows)] for c in range(cols)]


def _mat_mult(A: List[List[float]], B: List[List[float]]) -> List[List[float]]:
    """Multiply two matrices A (m x n) and B (n x p)."""
    m, n = len(A), len(A[0])
    p = len(B[0])
    result = [[0.0] * p for _ in range(m)]
    for i in range(m):
        for j in range(p):
            for k in range(n):
                result[i][j] += A[i][k] * B[k][j]
    return result


def _mat_vec_mult(A: List[List[float]], v: List[float]) -> List[float]:
    """Multiply matrix A by vector v."""
    return [_dot(row, v) for row in A]


def _solve_linear_system(A: List[List[float]], b: List[float]) -> List[float]:
    """
    Solve Ax = b using Gaussian elimination with partial pivoting.
    Returns x as a list of floats.
    """
    n = len(A)
    # Augmented matrix
    aug = [A[i][:] + [b[i]] for i in range(n)]
    
    for col in range(n):
        # Partial pivoting
        max_row = col
        for row in range(col + 1, n):
            if abs(aug[row][col]) > abs(aug[max_row][col]):
                max_row = row
        aug[col], aug[max_row] = aug[max_row], aug[col]
        
        if abs(aug[col][col]) < 1e-12:
            # Singular or near-singular matrix, use regularization
            aug[col][col] = 1e-12
        
        # Elimination
        for row in range(col + 1, n):
            factor = aug[row][col] / aug[col][col]
            for j in range(col, n + 1):
                aug[row][j] -= factor * aug[col][j]
    
    # Back substitution
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = aug[i][n]
        for j in range(i + 1, n):
            x[i] -= aug[i][j] * x[j]
        x[i] /= aug[i][i]
    
    return x


class PureLinearRegression:
    """
    Pure Python Linear Regression using OLS (Ordinary Least Squares).
    Solves: beta = (X^T X)^-1 X^T y
    """
    
    def __init__(self):
        self.coefficients: Optional[List[float]] = None
        self.intercept: float = 0.0
        self.feature_names: List[str] = []
    
    def fit(self, X: List[List[float]], y: List[float], feature_names: List[str] = None):
        """
        Fit the model.
        X: list of samples, each sample is a list of feature values
        y: list of target values
        """
        n_samples = len(X)
        if n_samples == 0:
            raise ValueError("Cannot fit with empty data")
        
        n_features = len(X[0])
        self.feature_names = feature_names or [f"f{i}" for i in range(n_features)]
        
        # Add intercept column (bias term)
        X_aug = [[1.0] + row for row in X]
        
        # Compute X^T X
        X_T = _transpose(X_aug)
        XtX = _mat_mult(X_T, X_aug)
        
        # Compute X^T y
        Xty = _mat_vec_mult(X_T, y)
        
        # Add small regularization for numerical stability
        for i in range(len(XtX)):
            XtX[i][i] += 1e-8
        
        # Solve for coefficients
        beta = _solve_linear_system(XtX, Xty)
        
        self.intercept = beta[0]
        self.coefficients = beta[1:]
    
    def predict(self, X: List[List[float]]) -> List[float]:
        """Predict target values for samples in X."""
        if self.coefficients is None:
            raise ValueError("Model not fitted")
        
        predictions = []
        for row in X:
            pred = self.intercept + _dot(self.coefficients, row)
            predictions.append(pred)
        return predictions


def compute_mse(y_true: List[float], y_pred: List[float]) -> float:
    """Mean Squared Error."""
    if len(y_true) == 0:
        return 0.0
    return sum((t - p) ** 2 for t, p in zip(y_true, y_pred)) / len(y_true)


def compute_mae(y_true: List[float], y_pred: List[float]) -> float:
    """Mean Absolute Error."""
    if len(y_true) == 0:
        return 0.0
    return sum(abs(t - p) for t, p in zip(y_true, y_pred)) / len(y_true)


def compute_baseline_mse(y_true: List[float]) -> float:
    """MSE of a baseline predictor that always predicts the mean."""
    if len(y_true) == 0:
        return 0.0
    mean = _mean(y_true)
    return sum((t - mean) ** 2 for t in y_true) / len(y_true)
