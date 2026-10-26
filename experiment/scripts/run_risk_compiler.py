import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from src.utils.config import PROCESSED_DIR, raw_file
from src.risk_compiler.kri_calculator import KRICalculator

def main():
    attack_path = raw_file("attack_samples_1sec.csv")
    benign_path = raw_file("benign_samples_1sec.csv")
    
    print(f"Loading {attack_path} and {benign_path}")
    # load in chunks if large
    attack_df = pd.read_csv(attack_path)
    benign_df = pd.read_csv(benign_path)
    print(f"Attack: {len(attack_df)}, Benign: {len(benign_df)}")
    
    calc = KRICalculator(benign_df, attack_df)
    kri_df = calc.compute_kri_for_tau(tau=0.99)
    kri_df.to_csv(PROCESSED_DIR / "kri_device_details_tau99.csv", index=False)
    print(kri_df.head())
    
    risk_df = calc.build_risk_scenarios(kri_df, tau=0.99, impact_profile='neutral')
    risk_df.to_csv(PROCESSED_DIR / "risk_scenarios_tau99_neutral.csv", index=False)
    print(risk_df)
    
if __name__ == '__main__':
    main()
