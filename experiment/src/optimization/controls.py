# Controls catalogue

CONTROLS = [
    {"id": "C1", "name": "Network segmentation and isolation", "burden": 4},
    {"id": "C2", "name": "Firewall and ACL filtering", "burden": 3},
    {"id": "C3", "name": "Rate limiting and traffic shaping", "burden": 2},
    {"id": "C4", "name": "Network intrusion detection/prevention", "burden": 4},
    {"id": "C5", "name": "Anti-spoofing protection", "burden": 2},
    {"id": "C6", "name": "Encrypted network communications", "burden": 3},
    {"id": "C7", "name": "Strong device and service authentication", "burden": 3},
    {"id": "C8", "name": "Brute-force protection and account lockout", "burden": 1},
    {"id": "C9", "name": "Secure remote administration and disabling insecure services", "burden": 2},
    {"id": "C10", "name": "Vulnerability and patch management", "burden": 3},
    {"id": "C11", "name": "Secure software and firmware update", "burden": 4},
    {"id": "C12", "name": "Malware protection / application allowlisting", "burden": 3},
    {"id": "C13", "name": "MQTT broker hardening and topic-level access control", "burden": 2},
    {"id": "C14", "name": "Web-service hardening and input validation", "burden": 2},
    {"id": "C15", "name": "Device quarantine and containment", "burden": 3},
    {"id": "C16", "name": "Security logging and continuous monitoring", "burden": 3},
]

# Frozen order: by threat families desc, burden asc, id
# As per paper
CONTROL_ORDER = ["C2", "C16", "C1", "C4", "C9", "C13", "C3", "C7", "C5", "C10", "C8", "C14", "C6", "C12", "C15", "C11"]

# Benchmark sizes and capacities
BENCHMARK_SIZES = [6, 8, 10, 12, 14, 16]
K_LOW = {6: 2, 8: 2, 10: 3, 12: 3, 14: 4, 16: 4}
K_MAIN = {6: 2, 8: 3, 10: 4, 12: 5, 14: 5, 16: 6}
K_HIGH = {6: 3, 8: 4, 10: 5, 12: 6, 14: 7, 16: 8}
