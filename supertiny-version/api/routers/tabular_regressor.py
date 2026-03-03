from typing import Dict, List, Any
from fastapi import APIRouter, Depends, Security
from fastapi_limiter.depends import RateLimiter

from api.config import DEFAULT_RL
from api.schemas.tabular_regressor_schemas import (
    AVAILABLE_MODELS,
    TrainPredictMetrics,
    TrainPredictRequest,
    TrainPredictResponse,
    Prediction,
)
from api.security.auth import get_current_user
from api.version import __version__ as api_version
from db.models import User
from models.pure_regression import (
    PureLinearRegression,
    compute_mse,
    compute_mae,
    compute_baseline_mse,
)

MODEL_VERSION = "1.0.0-pure"
PRED_SUFFIX = "_pred"

router = APIRouter(
    prefix="/tabular_regressor",
    tags=["tabular_regressor"],
    dependencies=[Depends(RateLimiter(times=DEFAULT_RL[0], seconds=DEFAULT_RL[1]))],
)


def _extract_features_and_targets(
    rows: List[Dict[str, Any]],
    feature_cols: List[str],
    target_cols: List[str] = None,
) -> tuple:
    """Extract feature matrix X and optionally target values y from rows."""
    X = []
    y_dict = {t: [] for t in (target_cols or [])}
    indices = []
    
    for row in rows:
        indices.append(row.get("index", 0))
        features = []
        for col in feature_cols:
            val = row.get(col, 0.0)
            features.append(float(val) if isinstance(val, (int, float)) else 0.0)
        X.append(features)
        
        if target_cols:
            for t in target_cols:
                val = row.get(t, 0.0)
                y_dict[t].append(float(val) if isinstance(val, (int, float)) else 0.0)
    
    return X, y_dict, indices


@router.post("/train_predict", response_model=TrainPredictResponse, summary="Train and predict")
def train_and_predict(
    payload: TrainPredictRequest,
    user: User = Security(get_current_user, scopes=["client"]),
):
    train_rows = payload.train_data.to_dict_rows()
    predict_rows = payload.predict_data.to_dict_rows()
    target_cols = payload.target_columns
    
    # Infer feature columns if not provided
    if payload.feature_columns:
        feature_cols = payload.feature_columns
    else:
        # All columns except index and targets
        all_cols = set()
        for row in train_rows:
            all_cols.update(row.keys())
        all_cols.discard("index")
        for t in target_cols:
            all_cols.discard(t)
        feature_cols = sorted(list(all_cols))
    
    # Extract data
    X_train, y_train, train_indices = _extract_features_and_targets(
        train_rows, feature_cols, target_cols
    )
    X_predict, _, predict_indices = _extract_features_and_targets(
        predict_rows, feature_cols
    )
    
    # Train models and compute metrics
    mse = {}
    mae = {}
    baseline_mse = {}
    predictions_per_target: Dict[str, List[float]] = {}
    
    for target in target_cols:
        y = y_train[target]
        
        # Train model
        model = PureLinearRegression()
        model.fit(X_train, y, feature_cols)
        
        # Predictions on train for metrics
        train_preds = model.predict(X_train)
        mse[target] = compute_mse(y, train_preds)
        mae[target] = compute_mae(y, train_preds)
        baseline_mse[target] = compute_baseline_mse(y)
        
        # Predictions on predict set
        predictions_per_target[target] = model.predict(X_predict)
    
    # Format predictions
    predictions = []
    for i, idx in enumerate(predict_indices):
        values = {}
        for target in target_cols:
            pred_key = target + PRED_SUFFIX
            values[pred_key] = predictions_per_target[target][i]
        predictions.append(Prediction(index=idx, values=values))
    
    return TrainPredictResponse(
        model_type=payload.model_type,
        model_version=MODEL_VERSION,
        api_version=api_version,
        targets=target_cols,
        metrics=TrainPredictMetrics(mse=mse, mae=mae, baseline_mse=baseline_mse),
        predictions=predictions,
    )


@router.post("/available_models", summary="Get available tabular regressor models")
def available_models():
    return {"available_models": AVAILABLE_MODELS}
