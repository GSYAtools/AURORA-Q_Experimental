import numpy as np
import pandas as pd
from pathlib import Path

from ..utils.config import KRI_V_FEATURE, KRI_S_FEATURES, KRI_D_FEATURES
from ..utils.mappings import DEVICE_TO_ASSET, RISK_SCENARIOS, ASSET_CLASSES_ORDER


class KRICalculator:
    def __init__(self, benign_df, attack_df):
        self.benign_df = benign_df
        self.attack_df = attack_df
        
    def compute_kri_for_tau(self, tau=0.99):
        # compute device-level bening quantiles
        devices = sorted(set(self.benign_df['device_name'].unique()) & set(self.attack_df['device_name'].unique()))
        benign_by_dev = {d: self.benign_df[self.benign_df['device_name'] == d] for d in devices}
        
        # build quantiles
        quantiles = {}
        for d in devices:
            b = benign_by_dev[d]
            quantiles[d] = {}
            quantiles[d][KRI_V_FEATURE] = b[KRI_V_FEATURE].quantile(tau)
            for f in KRI_S_FEATURES:
                quantiles[d][f] = b[f].quantile(tau)
            for f in KRI_D_FEATURES:
                quantiles[d][f] = b[f].quantile(tau)
        
        # compute KRI per (device, threat)
        results = []
        attack_by = self.attack_df.groupby(['device_name', 'label2'])
        for (dev, threat), df_attack in attack_by:
            if dev not in quantiles:
                continue
            qd = quantiles[dev]
            # KRI^V
            kri_v = (df_attack[KRI_V_FEATURE] > qd[KRI_V_FEATURE]).mean()
            # KRI^S
            kri_s_vals = []
            for f in KRI_S_FEATURES:
                kri_s_vals.append((df_attack[f] > qd[f]).astype(int).values)
            kri_s = np.max(np.column_stack(kri_s_vals), axis=1).mean() if kri_s_vals else 0.0
            # KRI^D
            kri_d_vals = []
            for f in KRI_D_FEATURES:
                kri_d_vals.append((df_attack[f] > qd[f]).astype(int).values)
            kri_d = np.max(np.column_stack(kri_d_vals), axis=1).mean() if kri_d_vals else 0.0
            e = (kri_v + kri_s + kri_d) / 3.0
            results.append({
                'device_name': dev,
                'threat': threat,
                'asset': DEVICE_TO_ASSET.get(dev),
                'kri_v': kri_v,
                'kri_s': kri_s,
                'kri_d': kri_d,
                'e_device': e,
                'n_windows': len(df_attack)
            })
        return pd.DataFrame(results)
    
    def build_risk_scenarios(self, kri_df, tau=0.99, impact_profile='neutral'):
        # aggregate by (asset, threat)
        threat_map = {
            'bruteforce': 'Brute force',
            'Brute Force': 'Brute force',
            'ddos': 'DDoS',
            'DDoS': 'DDoS',
            'dos': 'DoS',
            'DoS': 'DoS',
            'malware': 'Malware',
            'Malware': 'Malware',
            'mitm': 'MITM',
            'MITM': 'MITM',
            'recon': 'Reconnaissance',
            'Reconnaissance': 'Reconnaissance',
            'web': 'Web',
            'Web': 'Web',
        }
        kri_df = kri_df.copy()
        kri_df['threat_norm'] = kri_df['threat'].map(lambda x: threat_map.get(str(x).strip(), str(x)))
        
        # impact profiles
        if impact_profile == 'neutral':
            impact = {a: 1.0 for a in ASSET_CLASSES_ORDER}
        elif impact_profile == 'role':
            impact = {
                'core_infrastructure': 1.0,
                'industrial_sensors': 0.75,
                'cameras': 0.75,
                'smart_plug_groups': 0.50
            }
        else:
            impact = {a: 1.0 for a in ASSET_CLASSES_ORDER}
        
        scenarios = []
        for s in RISK_SCENARIOS:
            mask = (kri_df['asset'] == s['asset']) & (kri_df['threat_norm'] == s['threat'])
            sub = kri_df[mask]
            if len(sub) == 0:
                e_s = 0.0
            else:
                e_s = sub['e_device'].mean()
            r_s = e_s * impact.get(s['asset'], 1.0)
            scenarios.append({
                'risk_id': s['id'],
                'threat': s['threat'],
                'asset': s['asset'],
                'evidence': e_s,
                'impact': impact.get(s['asset'], 1.0),
                'risk_raw': r_s,
                'devices': s['devices']
            })
        df_s = pd.DataFrame(scenarios)
        total = df_s['risk_raw'].sum()
        if total > 0:
            df_s['rho'] = df_s['risk_raw'] / total
        else:
            df_s['rho'] = 1.0 / len(df_s)
        return df_s
