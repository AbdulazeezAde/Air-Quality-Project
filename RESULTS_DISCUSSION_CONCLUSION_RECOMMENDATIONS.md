# Results, Mobile UI Discussion, Conclusion and Recommendations

## Project Overview

This project implements a machine learning pipeline and mobile-oriented prediction service for estimating respiratory disease risk from air quality and weather conditions in Nigeria. The system models one representative city for each of the 36 Nigerian states and the Federal Capital Territory, giving 37 supported locations. The prediction task is a three-class classification problem with the output labels Low, Moderate and High respiratory risk.

The current implementation uses a dataset-backed FastAPI inference service and a mobile-oriented frontend design. For this report, the frontend screens are discussed as React Native mobile screens, using the same page structure and prediction flow already implemented in the project interface.

No notebook file was found in the current project directory during review. The results discussed here are therefore based on the current generated output files: `outputs/model_comparison.csv`, `outputs/evaluation_report.txt`, `outputs/preprocessing_report.txt`, the saved model artefacts, and `data/training_dataset.csv`.

## Dataset Summary

The final training dataset contains 33,300 records and covers 37 state/capital-city locations. The preprocessing stage removed outliers and reduced the working dataset to 31,871 records before feature preparation. The modelling task uses 29 input features covering pollutant concentration, weather readings, derived environmental indices, temporal features, lagged exposure variables, state/city encodings and geopolitical zone indicators.

The class distribution in the full dataset shows that Moderate risk is the dominant class:

| Risk Class | Label | Share |
|---|---:|---:|
| Low | 0 | 10.1% |
| Moderate | 1 | 77.9% |
| High | 2 | 12.0% |

This imbalance is important because a model can appear accurate by over-predicting the majority class. For this reason, the pipeline applies SMOTE balancing to the training split and selects the production model using macro F1 rather than accuracy alone.

Average environmental readings in the generated dataset are:

| Variable | Mean |
|---|---:|
| AQI | 111.83 |
| PM2.5 | 42.66 |
| PM10 | 81.99 |
| NO2 | 32.11 |
| SO2 | 12.56 |
| CO | 746.84 |
| O3 | 56.89 |
| Temperature | 30.41 C |
| Humidity | 65.43% |
| Wind speed | 3.14 m/s |

Average AQI varies across geopolitical zones. The North West has the highest mean AQI at 130.39, followed by the North East at 122.41 and the Federal Capital Territory at 114.42. The South East has the lowest mean AQI at 98.89. This geographic variation supports the need for location-specific predictions rather than a single national risk estimate.

## Model Training and Evaluation Results

Three models were trained and evaluated: Logistic Regression, Random Forest and XGBoost. The train/validation/test split used 70% for training, 15% for validation and 15% for testing. SMOTE was applied to the training data to reduce the impact of the imbalanced risk classes.

| Model | Accuracy | Precision | Recall | F1 Macro | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Logistic Regression | 0.7421 | 0.6166 | 0.8224 | 0.6654 | 0.9216 |
| Random Forest | 0.8107 | 0.6697 | 0.7918 | 0.7146 | 0.9132 |
| XGBoost | 0.8293 | 0.6942 | 0.7251 | 0.7084 | 0.9137 |

XGBoost achieved the highest overall accuracy at 82.93%, while Random Forest achieved the best macro F1 score at 71.46%. Since the dataset is imbalanced, macro F1 is a better selection metric because it gives more balanced attention to Low, Moderate and High risk classes. The selected production model is therefore Random Forest, saved as `models/best_model.joblib`.

The Random Forest model achieved:

| Metric | Value |
|---|---:|
| Accuracy | 81.07% |
| Precision | 66.97% |
| Recall | 79.18% |
| F1 Macro | 71.46% |
| ROC-AUC | 0.9132 |

The per-class results show that Moderate risk is easiest to classify, while Low and High risk remain more difficult because they have fewer samples. Random Forest produced an F1 score of 0.87 for Moderate risk, 0.64 for Low risk and 0.63 for High risk. XGBoost gave better overall accuracy but a slightly lower macro F1, meaning it performed a little less evenly across the three classes.

## Discussion of Results

The model results are suitable for a practical risk prediction system. The accuracy range of about 74% to 83% indicates that the models learned meaningful patterns from the air quality and weather variables without producing unrealistically perfect scores. This is important because a perfect or near-perfect score would be suspicious for an environmental health prediction task, especially when modelling real-world variability.

The selected Random Forest model provides a useful balance between accuracy and class-level fairness. Its macro F1 score shows that it performs better across minority classes than Logistic Regression and slightly better than XGBoost when all classes are considered equally. This is important for health-related prediction because missing High risk cases can have practical consequences for vulnerable users.

Feature importance from the XGBoost analysis shows that pollution burden and AQI-related variables are the strongest predictors. The top predictors include `poll_load_idx`, `aqi_cat`, `month_sin`, `month_cos`, `aqi`, `pm25`, `zone_South South`, `so2`, `co` and `state_enc`. This result is consistent with the project objective because respiratory risk should be strongly influenced by particulate matter, combined pollutant load, seasonal variation and location-specific pollution patterns.

The temporal features are also useful. Month sine/cosine features and season indicators help the model represent seasonal air quality changes, including dry-season dust and harmattan effects. Lagged pollutant features such as `pm25_lag1`, `pm25_lag2` and `aqi_lag1` allow the model to represent recent exposure rather than relying only on the current day.

## React Native Mobile UI Discussion

The mobile application should be structured around a small number of task-focused screens: Dashboard, Predict, Result Detail, Supported Cities, Prediction History and Statistics. The current frontend already follows this information architecture, and it can be mapped directly into React Native screens using Stack or Bottom Tab navigation.

The Dashboard screen should remain simple. Its main purpose is to let users start a prediction, browse supported cities and review recent trends. It should avoid unnecessary technical details such as model internals or raw API status because those do not help a normal mobile user make health decisions. A concise "Most recent prediction" card is useful because it gives the user quick context without forcing them into the history page.

The Predict screen is the central workflow. It should support two paths: automatic location detection using the phone GPS and manual city selection. When location permission is granted, the app should automatically call the backend prediction endpoint and navigate or scroll to the Result Detail screen. If permission is denied, the app should present a city picker covering all 36 states and Abuja. This design keeps the prediction workflow fast while still supporting users who do not want to share GPS location.

The Result Detail screen is the most important screen in the application. It should show the state/city, prediction date and time, risk classification, risk explanation, air quality metrics and weather readings. The final design should include AQI, PM2.5, PM10, NO2, SO2, CO, O3, pressure, temperature, humidity and wind speed. The screen should also show health advice tailored to Low, Moderate or High risk. This makes the result actionable rather than only numerical.

For High risk predictions, the app should advise users to avoid unnecessary outdoor activity, keep windows and doors closed where pollution is noticeable, use a protective mask outdoors and seek medical help if symptoms worsen. For Moderate risk, the advice should focus on sensitive groups reducing prolonged outdoor exposure and keeping medication available. For Low risk, the advice should confirm that normal activity is acceptable while encouraging continued monitoring for users with asthma or other respiratory conditions.

The Supported Cities screen should list the 37 supported locations and allow search by city, state or geopolitical zone. This is important because the app covers all states but uses one representative city per state. The History screen should store previous predictions with date, city, AQI and risk level so that users can review past exposure. The Statistics screen should show recent prediction counts, average AQI, average PM2.5, risk distribution and an AQI trend chart. These charts are useful for repeated users because they show whether their recent environment is improving or worsening.

For React Native implementation, the UI should use native mobile components: `FlatList` for city/history lists, permission APIs for geolocation, cards for metric groups, and a lightweight chart library for AQI trend visualization. The Result Detail screen should be scrollable, with stable card heights and clear spacing so that pollutant and weather values remain readable on small screens.

## Recommended Screenshots for Results and Discussion

The results and discussion chapter should include screenshots that prove both the machine learning workflow and the mobile user workflow. The screenshots should be taken from the React Native mobile version, or from a mobile-sized preview if the React Native implementation is not yet packaged. Each screenshot should be labelled clearly as a figure and referenced in the text.

| Figure | Screenshot | Where to Use It | What It Should Show |
|---|---|---|---|
| Figure 1 | Dashboard screen | UI discussion | The mobile landing screen with actions for prediction, supported cities and trends. |
| Figure 2 | Location permission / GPS detection screen | UI discussion | The app requesting or using the user's current location before prediction. |
| Figure 3 | Manual city selection screen | UI discussion | The fallback option where the user selects a state/capital city manually. |
| Figure 4 | Prediction loading state | UI discussion | The app preparing environmental readings after GPS or city selection. |
| Figure 5 | Low risk result detail screen | Results discussion | A complete result page showing Low risk, AQI values, weather readings and health advice. |
| Figure 6 | Moderate risk result detail screen | Results discussion | A complete result page showing Moderate risk and advice for sensitive groups. |
| Figure 7 | High risk result detail screen | Results discussion | A complete result page showing High risk, pollutant values and stronger health recommendations. |
| Figure 8 | Prediction history screen | UI discussion | Saved predictions with date/time, city, AQI and risk level. |
| Figure 9 | Statistics screen with AQI trend | Results discussion | Recent prediction summary, risk distribution and AQI trend chart. |
| Figure 10 | Supported cities screen | System coverage discussion | The list/search view showing that all 36 states and Abuja are supported. |

The most important screenshots are the three Result Detail examples: Low, Moderate and High risk. These should be included because they demonstrate that the system does more than return a class label. Each result screen should show the state/city, date and time, risk level, air quality details, weather details and risk-specific recommendations.

The Dashboard screenshot should be used to explain the navigation structure of the mobile app. It should show that the interface is task-focused and does not expose unnecessary model internals. The GPS screenshot should be used to explain how the app automatically detects location and runs prediction without requiring the user to manually enter feature values.

The Statistics screenshot should be placed near the discussion of AQI trends and saved predictions. It should show the AQI trend chart and risk distribution because those features support repeated use of the app. The Supported Cities screenshot should be placed near the dataset coverage discussion because it visually confirms that the application supports one representative city for each Nigerian state and the FCT.

Suggested captions:

1. Figure 1: Mobile dashboard showing the main prediction, city browsing and trend review actions.
2. Figure 2: GPS-based prediction flow showing automatic location detection.
3. Figure 3: Manual city selection screen for users who disable location access.
4. Figure 4: Prediction loading state while the backend prepares environmental readings.
5. Figure 5: Low risk result detail screen with air quality, weather readings and health advice.
6. Figure 6: Moderate risk result detail screen with recommendations for sensitive groups.
7. Figure 7: High risk result detail screen showing unhealthy air quality and protective health advice.
8. Figure 8: Prediction history screen showing previously saved risk predictions.
9. Figure 9: Statistics screen showing AQI trend and risk distribution.
10. Figure 10: Supported cities screen showing national coverage across Nigerian states and the FCT.

In the written discussion, each screenshot should be linked to a specific system function. Avoid adding screenshots only for decoration. For example, the High risk result screenshot should be discussed as evidence that the system translates model output into practical respiratory health guidance, while the Statistics screenshot should be discussed as evidence that the app supports monitoring over time.

## Conclusion

The project successfully demonstrates a complete respiratory risk prediction workflow for Nigeria using air quality, weather and location-based features. The dataset covers all 36 Nigerian states and the Federal Capital Territory through representative cities, and the modelling pipeline produces realistic performance rather than artificially perfect accuracy. The selected Random Forest model achieved 81.07% accuracy and the best macro F1 score of 71.46%, making it the most balanced model for the three-class risk problem.

The system also includes a backend inference API and a mobile-oriented user interface design. The most valuable part of the application is the Result Detail workflow, which translates model output into practical health guidance. By combining risk class, pollutant readings, weather conditions and recommendations, the app can support users in making daily decisions about outdoor exposure and respiratory health precautions.

## Recommendations

1. Keep Random Forest as the production model when class balance is the priority, but consider XGBoost or ONNX export when deployment size becomes more important.
2. Improve the dataset over time with more observed real-world Nigerian air quality data from stations, APIs and validated historical sources.
3. Continue evaluating the model with macro F1, recall and per-class metrics rather than accuracy alone.
4. Add calibration checks so that predicted probabilities can be trusted if confidence scores are reintroduced later.
5. Implement the frontend as a React Native mobile app with GPS auto-prediction, manual city fallback, detailed result display, history and AQI trend statistics.
6. Keep model artefacts and generated processed datasets out of Git when possible. Large models should be compressed, exported to ONNX, stored with Git LFS or regenerated from scripts.
7. Add user-facing disclaimers that the app provides respiratory risk guidance and should not replace professional medical advice.
8. Future work should include real-time API ingestion, background alerts for High risk locations and personalization for users with asthma, age-related vulnerability or other respiratory conditions.
