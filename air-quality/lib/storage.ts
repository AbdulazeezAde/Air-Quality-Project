import AsyncStorage from '@react-native-async-storage/async-storage';
import type { LocationPredictionResponse } from './api';

const LAST_PREDICTION_KEY = 'lastPrediction';

export async function saveLastPrediction(data: LocationPredictionResponse) {
  await AsyncStorage.setItem(LAST_PREDICTION_KEY, JSON.stringify(data));
}

export async function getLastPrediction(): Promise<LocationPredictionResponse | null> {
  try {
    const raw = await AsyncStorage.getItem(LAST_PREDICTION_KEY);
    return raw ? (JSON.parse(raw) as LocationPredictionResponse) : null;
  } catch {
    await AsyncStorage.removeItem(LAST_PREDICTION_KEY);
    return null;
  }
}
