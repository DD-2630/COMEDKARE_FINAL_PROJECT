"""SAHAYAK-AI | Predictive Personnel Stress & Welfare Monitoring System

A Privacy-First, Explainable ML + Cognitive Biomarker Dashboard for CAPF Welfare Officers.
Run with: streamlit run app.py
"""

import os
import sys
import json
import datetime as dt
from typing import Any, Dict, List

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
import joblib

# Add repo root to Python path
REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from core.privacy import pseudonymize_id, has_permission, ROLE_PERMISSIONS
from core.pss10 import score_pss10, PSS10_QUESTIONS, SCALE_OPTIONS
from core.interventions import generate_recommendations
from core.database import (
    init_db,
    get_all_personnel,
    get_personnel_by_pseudo_id,
    log_self_assessment,
    log_intervention,
    get_intervention_logs,
    update_personnel_assessment,
    get_counselor_requests,
    DEFAULT_DB_PATH,
)

# ============================================================================
# Golden Ratio Color System — "Sovereign Olive & Regimental Gold"
# Derived from Regimental Emerald Main (H=148°, S=62%, B=64%):
# - Main:   #3EA36B (H: 148.0°, S: 62.0%, B: 64.0% -> Regimental Emerald)
# - Accent: #F2735B (H - 137.5° = 10.5°, B: 95.0% -> Tactical Signal Coral)
# - Brass:  #E6B84C (Indian Army Regimental Gold Emblem Accent)
# - Light:  #9ECFA9 (S * (1 - 0.618) = 23.7%, B: 81.0% -> Sage Mist)
# - Dark:   #183E29 (B * 0.382 = 24.4% -> Deep Olive Obsidian)
# ============================================================================
GOLDEN_PALETTE = {
    "bg": "#070D0A",
    "main": "#3EA36B",
    "accent": "#F2735B",
    "brass": "#E6B84C",
    "light": "#9ECFA9",
    "dark": "#183E29",
}

ARMY_LOGO_DATA_URI = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAKAAAACICAYAAABgMOB2AABBBUlEQVR42u29d5hc53Hm+zuxc5icc0DOmcgAMwkGKydbu7IsW9bV2lr72r62177OWbJsaSWHVTIVSNEmQYKZiEQGAQxymDyYnHpmOvcJ+8c53ZjBDCCQAElQ7O95JDwEOpz+Tp363qp66y1hVmOdqesaoigiACbZlV3v3ErbmGEYSJKMHIlEME2dRFJH000EIbtJ2fXOLdMEWRJwqBKCICHLskQ0pvPfHl/IgvoCIrHUVVPNruy6bZZn/eFxKZxuHuR7z57F7ZKQAXTDYNncYu5eXUUqqeNyyZjZszi7bufRK0AspqGoEqoq8X/+6zSAZYACEIkmSSR1dh/p5OTFARwOCdPIWmF23QbjEwUSCZ3FswrZtLKSSDSZOWDlyS90O2WOnO3l608cJ8fvQNezBphdt74kSWB0PMGXP7WUBzfUTvk3+VqA6FRlcvwOgl4HetYDZtftMEDR8ndOdTq0k6dHKSa6bqIbZtYAs+u2LV03MWcILMTs1mTXe7myBphdWQPMrqwBZld2vSdLzm7BW1uCAMJ16pWmyYxAO7uyBnjbViKpk0wZGWOc/KckiTgVKUvoyBrgO7MMw6S2PEhViR+XQ0YQQBQFVEViYCRK92CYzp5xRDFbSM8a4G04ZjXNQJIERFEgEk3x8MY6GiqDjEdS5AacJJM6mm4Qi2u4nTIPrq/h6dcuc/hULx6XkvGEggCmYWY9Y9YAbyIqEwQSKYueVpDjYiycQBQEdNPE71Vp7gyRE3DS2hWi6eIAY+EEZYU+6iuD9A9HqSsPcPh0L6JkGS1YZA+nKiNJQpbkkTXA6y9JFIjGNYrz3WzbWI/Po5JIauzY10rblTFy/S4SCZ3WKyEaKnOoLgvQ3BmipjyA02FtZVVpAFEQGA8nWTy7kFULSpiIJNixt5VkyvKoRrbClE3DzHTsRuIpCvPcfOTe2Rw928fffe8oI2NxPvHAHH73c6sYGYtxoW0Y3TBJaQZbVlZSkOumssRPe/cY39t+ltHxOJtXVnDPmiqWzCrgqZcvkEoZfOLBOYyFE8TjWnazswZ4rfEJGAYU5nrYsLScnoEJnKpEXXmQy52j/OdrlxgajZEXcLJ8XjGxuMbc2jzygi7WLi7F71GpKPaxZWUlTofMyvklSKLAwaYeugcjnG4ewudW+PTDc5hdk5v1gFkDnLp0w8TE5LOPzCOe1Hj5QDsfuXcWteUBqkr9lBX6AOgdilJa6OXRzfVcGQjT3BXiQvsIz+y8THG+l5ULSjh2to+ewTBel8KSOUWsXVzKf3t0Pk++fJHLHSE++9h8gj4Hmm5k2x+yBmgdvYZusGZhKaGJBJpmIEsikVgK0wSXQ8GhSuiGSVmRl+bOELIkUpLvIaXpLJ9bxKObGwjHkvxwx3nygy7yAi4i8RQl+R4WNhTQMximrNBHWaGX/qEIRXluNM24bkI7G4R8gI7eeEKjoSpIZYmfSx2jbF1VSY7fybGzfSyeXch4OEE8oTG7JpeewTC9g2FWLSyh7UqI1itjhCYSzKvPp6YsQG1ZkNBEnEhMw6HIqKpEUtMRgMHRKPk5Li53jlJa6GNkPEH/cARFFj/QkfEH2gOapomqSPQMRMgLOFnQkM/yecUMh2L0D0cBaOkK4XYqtHePsWl5BU6HjNelUlbkxzBNasqC+NwqaxaVcvBUD119EyiyiNMhEZpIUJjjZnA0yicemMNDG2rxuBTWLy23vz97BH/g0zCiCNG4xhMvnOeXHpnHgZPdVJUEkGSB5s5Rqkr9xBM6XX0ThCYSrF9WznN7mvnY/bP57c+uJKUZxBM6//naJYrzPVQW+znTPISqSpQVeOkdCuNQZbr6JgBorM7lP1+/RM9AGJdDxviAW+EH3gBNE5wOicHRKD9+8QIPrKtBEAQWNBQQi2v0DISJxFLUVwZp7hxlbl0edeVBfvTieUoLvHjdCmdbhlk2t5jHttTz4htt+D0qHpeCyyEzqzqP4nwP337qJD6vyjOvX6a9Zxy/V81Gw1kDtJZhmLidCj2DYQ409bCosYAzl4cAi2BQkOvG63ZQV5HD+bYRAObV5yOLIuXFPgpzPThUiRffaGNoNEYypeN2yRy/0M+S2UV09IyxckEJ+968wpX+CQI+NdvwlTXA6UbocigcO9tHQ2UOs6rdXGgfQZZEq65rmsSTGoosYhgm7d1jmEB77xixuEZJvheHKmGaJnlBF7IkEhpPMBFJ0lCZwzM7m9l1tIv8oDNrfNkgZOalGwa5ficbl5fz5rk+FFmkKM9Ncb6HObV5OFQJTbPIB8vnFRPwqAgIeFwqSU2nZzCM26lQVugl4FVZMqeI05cHGQxFWb+0DEXObnfWA/6so9ilEI1plBf5kGWJsXCCiiIfsYSGbph43AqSKHCpfZR4UkeWRBIpnWQSKop8OB0SQ6MxugfCeNwKG5aVc/h0L0W5HpwOiSzsy3rAGZcgWBURr1vB41YoyvMQiSVRFQmAgqCL8XCCgNdB/3CUwlw3KU1HEMHvUTFME1ESKC3w0tk3TjiWBBPC0RQbllWAACktW/3IGuANomFFFhkZi9MzECY/x8Wc2jxqSv2cvjxIIqXjdSv0DkYoyvcgigKLZxeR63eiyCKiKBCPW15y5YIS8oIu7llTRTSuEUtotHSFstgva4A/YzNEgYlIkmNn+xBFgd7BCCUFXmbX5BHwOhiPJHGoEqJgqTy1dIXQdIM5tVZqZm59PpIkMDAcQZZELrSPsGZhKYokcuxsH06HnO0ZyRrgjTGg16Ww9/gVLrWPsnJBCRfahhkKxRgLJyjJ9xLwOlAVK9qdU5NHTVmA0fE4hmGiyiKxuEY0prFkdiHxhEYskeJy5yjdg2FURcxWP7IG+LOwoICumzy3p4WRUIz6yhzGwgn+5aenqCrxE/Q58LgUcoMu4kmNrr4wfo+DBY0FjIWT5AaczKnLIxxNUlnsJ6Ub/OD5c3icStb7ZQ3wJrygaeJ2ylxoG+H5vS3E4hr/8fw5WrpG+emrF/nDb7zBsbP9XOmfoDDXzaqFJRTlu/mzfznIP3z/GAPDUb72H2/idasIgsD2Xc0Mh2IfeNJBNg3zlowQHKrEhTYrES1LImPhBJ2948TiGi++0UpZkZdHNzdwoW2Eg03dDI3GSKR0Tl4c4PTlQV452M6ahaW8uL8Nj1vJCj1lDfDtYcK8oAtVlUgkdRqqcrnSH2ZwNEphrocndpxjdDzOwsYCEKCqxM/lzlFEUaC9ewxNs5qRkskkgpQVgM8ewW8pLWMiSSKza3JJJHUMw0SWRYJ+Bx63gtetYBgmBTlu3E4FAZhdk0ssroFppXVURcown7PGlzXAt2J+AGiagWGYxBNWI5FDkSjIcYMJdRVBDNMkkdJZPq8YWRKpLg0wqzqXpGbgdsqMha1asCRls89ZA3w70bBhcql9hFhcozDXTU2Z1X45Oh7nrsVlKLLEsN2s5HEp1FcGueeuakzTxKnKDAxH7cAja4BZA3zLBgiyLNLZP0E0nmLJnEKi8RTxhMbwWJyRUAzDMJmIJrnSP4HP4+DVgx30DoaZU5PHeDSJLAu2ykJ2P9/RIGTyBv88pBoEQSActaoebodMYa6b+9fWcvh0L6ZpsmR2IacuDxJPagiCQN9wBASTw6d7ME2T+sogLV0hasuDACSTOoqdvH4/P5AgXPXlt0lu5JYN0DRNdCNzTQiCpaWS1ucxTd53tHNdN1jUWMhH7m0kz+8intRZPLuQnoEJ+ocjbFhWTmmBl1hcI9fvYG5tPookMVaQYO2ScpouDnDm8hCbVlTgUEQOnuolNJHIVFDeLwYnCJbBGRndcAsTm5hWkCVbKSrzvTLAdKQnSSKSKKAbBsmkQTypkUzpACiKhEORkEThjjdGQYBkymBhYz7331XDlb4JXjvYwbol5ew51onTISNKIhdaRygv8qHIIppuIEsCrd1jlBd66R0Mc9/aal491M7Bph4WziqkIMfN3uNX6Ogdv+MT0mllr6Stj5PGsz6Pit+r4nYqlmCTINA/HGVkPI58C5o38q1caDSWYn59EX/+5Q3EEhqmaRKLa4yMxejqm+Bi+wjnW4dp7xlnIprEoUg4VTlDfboDTRDDMFmzsNRKoWhW6mXdkjLae8e53DHK0jlFGLpBbsDFI5vqaOseozDPw/1rq5mIJIklNIZDcT790Fyau0JWS2etVZq73Bm6I72gIFgnlqabhCNJAEoKPMyvL2DRrEIaq3Ioyvfgc6uoipiRpPvVP3nZbi19+2XGt22AhmHidMicujTEifP9PLqlgZGxOIosIku5iKKIaZpMRJK0dIV44+QV9r15hcudo+i6RfyURQHDNO8IjyAKApF4irVLyti6upqDTd3UVQRY2FjAzqOdjIUT6LqJyyHjdMgkEhqqIjG7Jo/egTD5OW6icQ2fWyUaS+JyyCyZVYjHrVJd6qcoz81LB9pJpPTMaXAneDsBSKR0YnGNgNfBppWV3LOqiqXziijK9SBJIrpuoOkGmm6i6QZBj8q3njrJm+f68bhvrblKvtUjSwD+6Jv7MU2TB9fXMToRt4CqjR8kyeowWzqniF/aNp9j5/rYsbeFg009hCYSuF0KqixivIfytgKWR/Z5VL740cVUlfr5g3/aS27AhSgKHD3Ti27AynnF/NIj83jzXB//tbOZ8XACr1vh0CmYW5vH/PoCnn79EivnFxOOpjhxoZ9HNzdQXeansSqXx7Y08J1nThPwOtDfQwuURAHDtNpRNU2notjH3auruX9tDY3VuciiQCypW+oQ9n02TWufgj4H39t+hm/++CQup3LLnX23jAEl2XpC/vAb+xmdSPDJB+cQjWukNAPRftKjiRRm3BrTuWl5JRuXVXChbZjtu5t57XAH/UNRnA4ZpyrZs2Tf3ZsjiAJxG06MRxK8uK+VHL+Llq4QCxryGRqNs2hWAcUFHs61DHPkdC+aZlBTFiCVMtAMgxMXBvB6VDYuK2fn4U7qKoJUFPv516ebyAs4udA2Qn1lkKDPQUp798fiCoLl5XXDZDySRJYEFtTn89CGOjatqKQoz0MqpRONW5Ikoh1MWkGZiVOVkGWR//2TE3zrySZcTjljmO95FCxJIqJo8tf/5zAtXSG+9IklBH1OJmw8IYqWqzRNCEetv2uszuX3fnkNn3poLi/ua+OFN1pp6x5DEgVcTsXSbHmXDFGwjb68yEf/cJQX9rVSXuRjZCyG3+Pgkw/OYXA0itupEI4ludQxSkWJH79HJSfgoncwTDKpc6l9lK/84nJOXx7i5QPtrFtaxmNbGtB0k3OtwzhUiTWLynj5QBte97vTF5zGd0nNIBpL4veq3LO6ikc21bN8fjEel0osnmIsnMgYaTrXohsmkigQ9Dvo6hvna//xJi/vb8PnUW9byu225AFN03qivW6VJ1++SNOFAX7t44vZuLwSgKg9g1gUrz5VsYRGNK5RmOfhVz+2mA/fO4vdxzp5bnczpy4NoekGHpdiHxfvLE40TQsq+D0qsbhGWYGXwdEYzV0hmjtDmMAD62qYVZ1DPKGT0kxEBLxu1QLvtpSvyynbQkReNN2guTPEmeYh7l9bgyKLDI7E7ODrnXd/6X2OJ6yMREm+hw/d3cBDG+qYU5uHgEDUNjxREDLz3NKGJ4r2fiQ0fvLyBf796VP0DkUs+HAbHxz5dt5E0zQJeFXaesb4rb/bzaYVFXz64XksnlVoGWI8hWFaGCT9pKXscN/llPnQ3Y08uK6WI2d6eXZXMwebehgLJ3A531mcmP7EMy3DzKnNw+VSqHAp5AZqcTtkhsbiDI3G2Hm4k3VLy/G4ZIZCUQTR8pyabtI/EmXr6mqOnO5lPJykpixAXUWQY2f7iURTVBT7kEWRN8/1Wd1x75D3S+O7SCyFaZg0VOXw0IZa7llTTXmRn5SmZ6SDRfGq4aVTZLIoELAN79WD7Tyx4xzHzw/gdEj4Peptz17cdjqWblh5IxPYebiT/Se72bC0gg/f08jSuUUoskQknkLXTURBQBAEJMHCGWPhJJIosH5pBWuXlHO+ZZjn9jTz+uEO+offWZwoCgKh8TjlxT6OnOlFVWT2n+imsSqH/BwXpfk5DI5G6R0Mc++aanYe6WRgOIpuWNHhlpVVaJrBd589w5yaPOoqggyHYjRUBinIdbNmYSm7j3USGk/gcSu39fqvxXeKLLJ8bhGPbG5gw7JycnxOYgnt6jE7yduZpolhJ5VdTpXxcILn97bw9GuXOHFhAEGAgFfFMN+Z1Nk7wgdMJ5t99hPzysF2dh/rYvncIh7b2sDaxWUEvA5i8RRJzUC0s+6SjczTOHF2bS4LGlfz6Yfn8tIbFk5s7QohySJuhwK3CSeapolDlejsG+ds8zCf//Aimi4OEoklGR6L0TNgYbzFswtp7xmnvMjHvXdVMxyKEZpIUJzvITfg4ocvnKOuIsj962qQJZG27jGWzSuiosgPIjy/txVZun3crDS+S2kGE/EkXrfKvWuqeWxLA8vnFeNQJaJxjdAMx6xhl9GcqpWb7RsO8/Rrl3hudzMX2kcQBQGPS8k4lXdqvaOE1PSFp/tmD57q5dCpXubU5rJtYx1bV1dTnOchntRIJPXr4EQozPPwhY8u5kP3zGL30U6e3d3M6cuD6Lp5W3GiJIr804+O094zxsr5Jfzxr62lo3eclGYQGo9nGtEN08ShyoiiQGWJH6cqo0gin9k2j4DXYeFCw2T5vGLygi7++YfHeXF/G5FoClW9dUUs6+SAeFInnrCYOo9squeRzfXMrc0DAaIxjURKn3LMpg0PAdz2vrVeCbFjbysv7W+ls28CVZbwutWrr32H17vCiE4botdtPVEX20c503yE/9hxjvvX1vLg+lrqKoLohkksnQa4Hk68p5EH1tVy+HQPz+y8zKHTvYTDSdwuBcU2jrdzf9OBiGGYfPfZM2zf3cKP/+ZhGqtyudQxQl7QhW5YiWhVERkYiWaUVIM+Bw6HVW7UdIOgz0GO34nfo3LifD/f3X6GoM+Bqt5aFSTzYMY1UppOVamfB9fX8uD6OqpLrAaoyKSAL32ipPGdJFqBk24YnLo0wPZdll7NcCiGyykT9Dqs176LabB3lZKf/mEuh4zbCYOjMf7lp008/dolNi2v4JHN9SxsLMjcWN24Pk7cuLyS9UvLOX15iO27LrPraBdDoRguh2yLBL31unP65QU5lurBV/52F0vnFCGKArIkoioi8YTlVdwumRy/E0kU6R+OIIqidbwK0DcYIanpDI3GeP1wB163iiyJb/somxJY2O2gj2yu5+7VVRTleYgnNMYiyeviO0UW8TlVIrEku4528uzOyxw+3Us0nsLtUgj6HBbh4D0oj74nPSGGaYK9MQ6fg3hS4z9fv8SL+9tYNb+YR7c0sGZhKQGvg2g8ZSW1Z8KJAixoKGDx7EI+sy3Ejn2tvLS/jc7ecRRZwuWU39ZRYtHoBdq6xzjXMpyBBYZhUpDrJpXSCUeTCLaXTosOGaZlxbphlaySKYOSfA95AadVtJfFm8Z/MwUWK+YV8/jWBtYvLcfnsTB0aCKBKDD1mLVPgTS+GxyNsmNPC9t3N3Omecju/FMIeN87w3tPDXCyx9HtoyGdX9p7/Ar7TnQzvz6PRzbVs2VlFQU5buJJjXhSz9yY9JMejVvlorIiH//PJ5fx0ftm89qhdp7b3cL5tmEELG+Vvpk3c+MNw8zIsuUFXZimNW4+kTQottWyjp/vR0BAsylKgiDgtA3RNEwkWSSZ0snxO6ivzOHgqR4SSd2CFTdheFcDC4V71lTx+NZGVswtRlUlIrGZ83dpfOdyKCiSQFvPGC+90caLb7TS1j2OIgu4nVeDtzuBEHJHdMWlDdHCiSqYcLZlhKaLB/nB8+d4cF0tD6yrparMn5FHuzZgSaZ04kkdv0fl0w/NY9umevYfv8J/7Wzm+Pk+kikDt1NBlq4fsFh0LJ0V80sIelXKi/1csTWfcwMunA6JeNIq3H/m4Xk0XRpkYUMBO490MDASZfGsQlxOmdryICNjcTwuhYGRKBPRJL/64UX8y09PEUtoFhnhOoFFmhiQn+PioQ21PLalgXn1+XZCXyNukxmuzd+l8Z1hGJxpGeS5Xc3sPNrF4IiVvgp41auw5A4i49xxbZnp49LtkBGcMr2DEb7x4xM89cpFNq+s5JFN9cyrz0cUrEx+OmufxomabhIKJ5BFgfvX1bJlVRXHz/fzzM7LvHH8yk0QIAQ2La+gZzCMz62SE3CS43cwHk4yMpYiL+jCoVheqCTfg8+jZEa4jozHuXtuFYOjMVKaTkoTcaoSbqcbWbZGPQjCVOObXLFIpHQqinw8sK6WhzfUUlMeRNONqYnjTGBxLb5LsfvYVXwXiaVwO9P4jju2L/mO7QtOP6mqIuG0j52fvHyBHftaWLOwjMe21LNyfglel0IkrqHpRsaLSPZNHo8kEQWBlfNLWLWghAttIxYB4lAHfcMRnOr0xLYgwJEzfYyHEyyeXcjQqFUbnlOTy9rFZRy1hYsKc91c7BihpjyAYZgkUhr1FUG6+iYYm0hwunmQD98zi3hS58SFARIpHVWxjmXBPjrTgYVhmMyqymHbpnruvauaknwv8aTG+AyBxYz4bm8L23e3cObyYEbj8E7Ad+9rA5wcyel2iiRo48TXD3ew51gXCxsLeHRzPZuWV5AbcBGzvUgmYLFvXDo10VCVw+9+bpVNgGhlx75WWrvHkCUBt8MiQEiiyIET3TgdEs1doxiGiWHA/pM9XGgbIRxLoWkGxfke+oajtF0Zs3CdCdv3tCCJAj63ysBIlG8/1YRDlRCAsYkEiZSBbEv8WowUkaWzi3hsaz0bl1UQ8DmtwCI8Q2CRzt85LEZye88YL77RxktvtNLWM44sinccvvu5MMCZcKLPY+HEposDHD/fT31FkIc21HHfWqvemUzpmV7emRLbBTluvvARK7G962gnz+66zJnLVnTocSmIgmAzvAHBasXxeVSiCUsjWpElhkIx3A7Znp5uMadNuyF9dCKB26lgmCaxhIaAQCyhW/8dT+FxqWxdVcXjWxtYMb8Yl0MmEtOmBRbT8Z3JmeZBtu9uZtfRTgZHYzhVmYBHverF32d9T+9LaY4MTnRZigQdveN89QfH+MlL57lnTTUPb6xjVnUepmnOTIDQDBKpBC6nzIfvmcUD62o4dKqXZ2z8ZBmJgqpYuTvTNDFsapL1DJiWWLlpZrrFJkPJdKCTxmyJhE48aQUW2zbU8sjmhgyOjcRSjKWS1wQWM+A7+0GZhu8M3te6M+9rbZi0ITpUGZdDJhRO8r3tZ3l2VzPrl5bz2JYGFs8pRJWlaxLbFk60EtsJJFFg84pKNiwr59SlQZ7ddZndR7sYGY9biW1lemL7RjnudDdZNK6h6wZVJX4eWFfDA+tqqS4LoOnGFIpaOrC4Pr5rznjoKfm7nwPF1Z8LcaI0TpQlwZ5EabJjXyuvHupg+bwiHt/SwNolZTeV2F7UWMjSOUU0d42yY28rL+9v40r/hBUMOa6f2J6cOJ6IWB5tfn0+2zbVsdnOZSauF1hk8ndWTbm918J3L+5rpb17HOkOzN9lDfAGOFEQJhEgmno51NTL3LpcHtlUz9ZV1RTm3jixDVBZEuA3Pr2cj98/m1cPtvPcnhYuto8gCJYxiHZnX9qjJjWDaDyJz62yxU4XrVpYgselTiJ+Xg0s0phNtPGdaZqcbRli++5mdh7uZMDO3/m9719894EzwMnrWgLEhbZRTl8+xBM7ztsF/FqqSv2krpfYTmrEE1an2Ge2zeeRzfW8cbybZ3dd5vi5AZKajtupEE9ZkXdJnofHNtfz8MY65tZdzVNeL7CQJRGvVyGe0HjjRBfPvN7MwaZuwu+T/F3WAN8iTrQIEDK9Q3Zi+9WLmd6IObV5VvPUJCbO5MT2WDiBLIk8uL6Wu1dbie1nd11m/4keKoq9PLS+jrvXVFFe5COlGZYXNa9lHNvET8WS+xgdj7P9YDvP7LpM08XBTAvC+yV/lzXAW0xsh6MpfvjCeZ7b08L6peU8vrWBpXNsxvYMAYtpTkpsLyhh5YISWrtC5AVc5Oe4iMY1xsLJaY096QfA6ZDt0bAT/PhAO8/vacmIWbonNWF90JRUP3AKqZMDljQB4sU32nj9cCcr5hXzC3c3cNckxvZkg8gktu3SWFVpAE0zGB1PTCN+pqNhj8sirjZ3jLJ9TzOvHGinezCMQ5Ey3WWGYX5g9aM/sBK9kxPb6YDlQFMPB0/1sLAxn8e3NHLX4jK8bmWacaRxYiKpAcJ1BSiTKZ1zzUPseKOFXUc6GQ7FcdvET8MkO66VrEZ0JmCZ3Hxz9Ew/+97s5r611fz+59eQH3Sh6dObyYXrUKtMm7J/7Gwff/KtA7ReCZEXdFmsat3ICpZnDXB6/k4zTEITCRRJZPXCErZttNIo6WN6Jlsz7L+/1hAFQSCR0lm5oITv/dmDvLS/jef2NNPWPXZLRNmsAf4crUz+LqUTtYV57rurmm2b6lk+r9hKsSQsls0U75bO39ldY7qRrvdOTS6n9WYKct38yocX8fjWBl4/3MH2Xc2cbRnGBDxOCx/eKQJNWQN8NwzvGsWA0gIvH7m3ioc21DGrJneaYoBwjdCmLAn4vCqJpM7h0z3k+q2hhil9avolbYQpTSeR0nG7FD52/xwe2lDHgZPdPLvzMkfP9hGL6nhccqbb7oNmiB8YA0y3bkaiKUxMZlXlZhQDSgu9JDXjOooB6fydiNuhEpqIs2NvC8/uaubN8/14nYpFlN1cz8KGAkRRvEqUndZQZdWd71lTzaaVlZy6MMCzu5vZc6yLkbH4LTVUZQ3wNh6Nt0t/OIPvdIt/pyoSKxcU8+jmBtYtKSPod07N311bn7Xzdw5FonsgzJOHLvD8nlYupUtyLoV4Sufp1y7x4httrFpQwqNbGli9sJSAV71u3XnCrgcvnlPEsnnFtHSFeGFfCy/tb6Orb+IdwYmiTdK908Qx7ygDtJqtLWk3t1N+262M1ypCBXwOHlxfw6ObrWSzqkhEMx1lwvT6rI3vBEHgUscIO/a28MrBdnr6w6iqhHdS/m5yQ9WeY13sO36F+fX5PLKpns0rK2/cUGUzYiqK/Xz5U8v52P1zeP1wB8/vaeHctTjxbT6QaQpZLKkhCQLKHTaxU75zjE8gkdSYX59PbsDFsbO9jI4nMsoHN7NnacXPeMJq3inJ9/DhuxvZtqmOWdW5mNiNPcmZG3tkySKeJlI6R870sn1XM/tOXCE0bnEHA77pjdtTGqpsouyZlmFOXhzgB8+f5YF1tTywroaq0gC6bhJNXMWJVxuqNOJJDb9H5ZMPzmXbxnoONnXz7K5mjp7pJRbV8LiUt4wTTdPqo5YlkcbqXOJJjZ6B8B2lUy3fSd5P0w0+++h87ltbw6lLg+w51sVTr1zM0JvMn/GUR+0SWl15kIc21HL/upoMQzocvT7/zqFIFp9wIs6Ofa0W4eD8AImkjuctNG5f21DVMxjhGz85wZOvXGTLykq2bapjfl2Bpa89A07UrsWJKyo5dWmAZ3c1s/dYF8NjcVzOmfmJ043PKjtuXVXF3aurWLe0nB17W/hf39h/R+lUy3eM8WkGuQEnVaUBQhMJGqtzCfgcPPXKxat5DXN6GkXTDcYjKUvxs7GAxzbXs2lFJXl2j8hMilCTCQqKItE9MMGrB9rZsa+VSx0jmV5ipyq9rfrstXXnaCzFky9fYMfeFlYtLOWxzfWsXHBjnGjVnWHx7CKWzS2muXOUHXtbeGl/O90DNk50WCql13rF9L54XA7+5y+tIC/gIpHSmVObR8CrWgqtIncEvesO8YACmq6TF3CRG3CiaQaCA376ykV6BsPk+p0ZI5jSxpi0Gr/vvauahzfUsmK+zb+LpaYpQk3Bd26Lyn+xfYTn97by6sF2euz67GRhnlvVcZ7cUJXGibuOdLL3zS7m1+fz6KYGNq2ssHBiYipOlK7BiVWlAX7zMyv42P1zeO1QOy++0caFthE0zcDllO0WAewmesurd/VNsH13M5/ZNp94QqMgx01e0MWV/jCqKGGSbUzPPLGGYRLwOnCocqb5/NjZvsxxI9geL50qaazOYeuqKjavqKSuIohwE/w7n1chntA5dKqH7buaeeNEN2N2A9E7KcwzU0PVmeYhmi4O8oPnAzywrob719XaAkMmsRlwYiKpEUtoBP1OPrNtPo9vaeTNc328fLCNgyd7rAYlx1WvbQKSJHKwqYdPPDAXBCuiD/qcdPSMI9jpnqwBZo4tUFUJUbCYKsOhGD2DYRRFQhQtKbJUymDlghI+dHcjqxeVEvQ6SKT0qYpQ4sz4bmQ8zmuH2tm+q5mTFwfsSPvdF+bJ4ER7xGv3QJh//tEJnnz5IltWVbJt489ovNcMxlIWTly/rIL1yyvo6BnjlQMWa7ujZ8ySDsbKXXb2jjMyFiPgc1j62w4ZIxsFz3QIWyOy0t4uqRn2FCKR8UiKolw3/+PTy7hndTWKYiV70/2zM+I7+1jq6pvglQNt7NjXSnNnKMO/czmsUtl7RQxIX+eUxvuXLvD83hbWLCzlsS0NVuO9WyEa00hd03gPV4U8Swu8/OpHFvOhuxv58UsX+P5zZ0lpBg7VlhJJaOT4nTYUMe+o2Z13hgHax81EJElS05FEkVy/E69Lpbt/hHVLy/n9z6+mvjKH8XCCWJIb6KNY9KnzrcM8t6eF1w9bKgjX8u/ulIaymXDi64c72XPsCgsbLZy4cUVFJqia3Hg/RRcnYZX7vvzJpSyZVcCf/9thLnWM0FiVa7GsDRPDNAlHU3dMAHLHGKBpN3aHJhJEokkCPidOp8xvfHoZ45Ek96ypRlUkQuNxay6dwJTAQpFEfC6FWFyz+jZ2X+bAyR4moskMvrvT+XczN94Pcvz8AHXPB3lofS33r62hvHhS473A1TSOZJX7Rsfj3LWknH/9owBP7DhHeZEPv0e11LaiSYZCMRTpzghA7ggDtJ5kEA1ouRLiTPMwd6+uYjySZNOKSiRJJBxNEk9qSJKYaQw3bFazz+tgZCzGi/tbp414CL5P+yuubbzv7LVmdPzk5Qvcu6aahzfVM6sqF9242lCVDtIkSWQikiQv6OZ3PrfaYvvENPxeB68dbqf1SoiCoNua12d+gKPgjByZjVHyc1x86sG5VJcFMjp66VFRae0VExNJFJFkCaciMRZO8KMXz/Hkyxdp7goh20Nu0i2T73fi55TGe6fM2KTG+00rKvnIvbNY0JAPCMSTGrpuHbMZFs6EnsmBJlMaNaUBHlxXy4GmbmIJHe+7NIfljjLAaTrHJX7uX1fDg+vrqC0LkEhZUmeTiZ6iXfhPpaxjZHggxpvn+vmvnZc51zKEqkhT9FH0nzMiiWma6PrUxvtnd1kqXxuXl1vDZ2ry8HtVHKqMrhuWDuGkaCOZ0plVk8ff/9ZmTlzo56evXGTv8SuEwgk8TmVKHvHn0gDTT1o4mkQQBObV5bFtUz1bVlZSmOshkbR0jkV7ioFppNsjLdHG5/Y0s/toJ33DUYZCMULjCRRZJGDn7z4INPfJjfcBr5ppqHrtUAclBV7KC71UlvjZsqqShY2FGQ+aZm4nkpbg0uLZRSydU8y51iGe2XmZ1w93MDhyNY/4btLB5HfD8DRbXNzlkFi/pJxHt9SzZlEZXvdV1YDJXGKPU0YQhEwQ0dI1xJ9++yCiKOBQJZuBon5gDG+mNXUEBvQNRbjSP8H+kz08+cpFvvunDzCvPp9ozCIymKZJ1GZup6srs6pz+YPPW/P6XtjbygtvtFr62nbulHfBEG+bAV5ti7AYKemh1GPhJH6PyraNdTy+tYHFswuRJJFobKrhybKlb5dIahxs6mEoFOXBdXVE4ynm1ubx5U8t5Z9+eBxJElEkEd0wPrA09pkM0WXr1oyMx3l0Qz0NVTnE4houp8zRs7343CrzGwrQdYNoXLOl4jSidh7xS59YykfuncWrhzrYvvsy51tHkCURt1PO8Ajfif2Wb93wLIPTdCMDZg3DJKVZcz0e2VTHJx+aw5ya/Iw+XtppCVwlfPYPR3hhbwsv7m+j6eIgumFQWexn8exCJiJJ/vvjC/G4FL71VBOjY/HM6Pjssu7BRCSJIMIvbpvLlz+5DN2wpj/1Dob5vX/cSzKls3VVFQ9vrGPxrEJUVSIas3peEklLX9vrUfnUQ3PZtqmOXUc6+dEL5znbMoQsSaiKmIm00/Xq2xG8yLf6wxNJDd0wyfE5Mt3/bpdCfXmQRzbXs2xuMbphEI4mM5knqxohIyBwuXOEF/e18eqhdjp7x5Fsdfp4wuQv//0w3/rDe/C6VSYiST714FxWLSjhJy9dYPexrgzF6gNreFiYUNcMVi0s4TMPz+WuxWVEYqlMs9Of/+shxiYsPuMzOy/z0v42lswuZNvGetYtLSPX78pMqkppBmMTCWRZ4NHNDWxeUckL+1p4YZ/F1E5plshm0h4c5HTIt8wtlN++8VnBQWNVLr/y4YVUlwVwOWRkWcSpyrhd1kC+iWjSHucq2APxZGJxjUNNPWzf3cyBk92MjidwOWQroLBBs8shc6l9hP/v6/v4m9/ciNetMDIep7zYzx9+YS0fvW+YX//z1wjZG/ZBO44Fmz/od6v8r1+7izULSxElgbFwEqcqI0kC/+sbb3CwqScTsKR1Z46c7uPwqV7qKoPcv7aGe9fUUFXqtydVaWiaQWgijiJLfPyBuTyyqYH+kQjxhI5uT2M62zLEk69cZGQsjiy9/f1/2wYoCgKJhMZjW+p5eGM9g6PRDGXPMEzCkSSGaSmJupxWcbx/JMqOfa3s2NvCqUuDJDUDz3UIAbph4vOoHGzq4Ut/+Rp//GtraajMsQa+iJZGcnqItPEBBIOmCbIoMB5J4nUpIAiMjifI8zsZGY/xp98+yOuHO6bM903/6bEVwzp6xvn6E8f58YsX2LCsnAc31LGwoQCnw2KFJxIaIXvATmmBN3MEm8DW1VWIosDfffcoQZ/jbSe137YBmvZRqsgi45EkyZSRqc2mAxKfW2UimuTwkU7eOHGFw6d66eqfmEIIuBHhUzdM/B6V05eH+Pwfv8znfmEBj21uwDRNvrf97NVz6AMajIiiQCyW4gfPn+Xrv1uC5HdyoKmbv//+UZo7QwR8jhlVVK9Vlo3EUjz92iV27GtlUWMhm1dWsHJBCTVlQQy779lMGZnyna5bBYGA14F4k+0St/8Itn/IwEgUWbwKTjPey62y83AH33zyBG1XxtB0E6fjrRMCdMMSDg/HUvzlvx22cl75Hs63DuNyKh9odQHdMPG6FN440c2//WcT/cNRnnz5Ykag82dJ+F5LhDBMk2Pn+jh8uoccv5Olc4r4/IcXMbs6l3A0lQn6TNHyviNjMSvH+F4YoGmCoogcONnDZx+db0VFhiXmnRNw8tL+Nn7va3uBqzVNwxb7fqvLGp1lVQFOXhzk+Pl+PC71jmsxfK+WLIn84xPHMeyHVRSFt5QfnUyE8Nj3KpkyeO1QBycvDPC139nCwsZCxsMJJFm0/l3TOXKmz5oOcCte/O2+MS2Y3XRpgB++cJ68gBNVkcjPcXGwqYc/+dYBO7cnZ47ZW7GXdNLZ7ZAzkrbZdXV5XMqU0+Vt31f7XgkC5AScjEeS/N4/7qW9Z4yg36J15QVdvLCvlaNnevHc4il0S2kY0zBxORT+95MnMU2TrauqOHy6l2/+5ATJlI6qSLe9UnGnzTq7U9Y7AUU0uz+7bzjCV/5mJ3/whTXMry/g+b0t/N13j6LIt07rujUDBERLlYd/+tEJvvPMGcLRFKoqocpSVv3p5wRnup0KXf0TfPkvX6e82EdHz7gVhcviLZ9Et1wJSRthWinK61Ys8qdpTomIuY7jut6/X3eq6Q0c4OT3XG9fbuY1N/M6IfN/vCVo8Xa+/3qQ5Gbed72poNe+5kbXZRgmTlXGME1aukI4VDmD6W8Zv96WnBRg6AaGYZXkJFHM5It0zbA6tOwOr2uvWdOtSUSTJSsM08TQzWkZFgHrNZIkzFgoT3+WIEyXy538RKc9syxdHwJPvi5phkSrblPcb/RdMxntZM6edKPv18wZjzeBNPHUYkJfq9Kg6UZm3ybv6fVek77+lGZMCWpmhD72v6U0/Wfu37trgCY4VClTEI/ELK6fJIkEPE5E0SKXJpL6tJvp96goskgiqRNNaGBPCnI5LAbH5BjfMExrPH3YmiDudMhTboDfoyJLVgQ4U5nONE1cqozTKWOaJuFIyqI3zfCbMtdlqyrI0tXjxjTB7ZRxOCzu3c2WBHXTxOOSUVUZM1MlmtlDBf3qjAqspmGS1KzSZjJlZHpgTHu0V9ClZhq7UppOJKZNkZhTZIGgy2U/qNiq/hoFOS503XqgxsKJGbyinfsLODL7MDaR/Jme+h03QEm0Lnjbxtn8+ieWkkrp/Mm3DvDa4U4WNOTz9/9zM26XwqWOEX7r73bbbYbYm2byR796Fyvml/DMzsv8zXcOoxsmj22ewxc/voTxSMK6CWbaK1lEy3Otw/zHc2dp7R7DY5f8TNPk///iWhbOKuRc8xBf+dud6Mb0o+VPfn0tc2rzUWSRf/+vU3z32TNTqgVpT/VnX1pHY3UuE5Ekv/0Pu2nuCllKBFiqBZ/7hQV8+qG5nGsZ5jf/dieJlJ4ZE3u94MmpSvzDb2+hpMCLKov87feO8vyeFitnZ0eemm7lUL/2/24lP8dFKmVMM+JEQiM0keD5PS08v7cFl0NmIppk1fwK/viLawnHUrgcMl39E/yPv3qdZEpHliXGJhJ84SML+cVt8wlNxPF5HBw53ctX/nYnv/7xJTy8oQ7dMNm++zJf/cGbmeuyHIjGH3x+BZtXViGK8E8/PM7Tr13KDFF819Mw1x7BTlUmL+AiJ+CyFZhMZFEgN+jC5ZBZt6Scj943i3A0OeXI8ntU8oIui7Nmf5hTlckNuAj6nBTleSgp9FJa6KW2Isi8+nx+YWsj//rH97NsThFRu/Ce+ayAC7+djphcMYgnNObV5bF6URkup4LPq/Lwhjr8XgeaYUzzggGvA7/XQVVpgC9+bLH9xFz1Bm6nTF7Qhd+r3tRDGotrrJhXwuLZRbic1u/btrEuM/Tw2qM64HOS47d0pUsKvJQUWPtQVexnTm0eS+cW8WdfXs8nHphDJJ5CEAQURSI34CI34MLjVphbm2e1OKR0ME0cqsiK+SUEfA7rswMuvG6Llv+jF88TS2gEfA4+dt9slswuJBJLochWT86ahSVs21RPXtBFW/cYL+xrxe1UMG8x0LwtBph+wlOagaZd5emZdiivGwZj4QS/+Mg8ZlXnEo1rVp+HjbVS2lTh7jTjQpIE/vWnTfzyH73Eb/z1Tn7va3t4YV8LEVty7fd+eTUBn8OS8rB1AFOagaZPv6GabnDPmmoU2epJjMZS1FYEWTGvmGhMm4aVNN3CiqPjcTYsq+TBDXWMRxIZ3KYbM3/XdQM1UeDeu6oxDMNqQY0mWdhYyLz6fGKJq/uRXilNRxKhuWuUX/uzV/jSX7zGl//yNb70F6/yv588yUQ4SSSW4mP3zyYv4LL2HTL3IJnUcSgyCxoK0DSTlG5QlOehpjRAJJpENwx7qruBwyHT2TvBP//oOKZhoigSv/rRxciSiKYbOFWZX/7QIiRJZDyS4Gs/eJN4Qr/lMtxtNcA0dpmuJE9G3y7gdfLFjy22nnhh6nuEGRC7IopcaB9hr627t31XC1/5m13s2NuKYZjUVgS5765qIvFUhr5/7TVYc9x0ivM8rF1ShmmaXGgbZmQsjlOVuW9tTUa8cabfIksCyZTOr3xoEcX5nszEc+E6v3faBguW960tD7B8XjGabnK2eYiJiEXUvXdNtf0AzeQ5RcKxJAeaejh8qpcDJ3vYf7KHr/3gGE2XBlBlEZ9bpSjPTcr+DFEU0HSDnsEwggiLZhWgKhbGnlWdS2Gem9GJBMOhGIosZQKjgNfBC/ta2fNmF4IgsGJ+MY9uqedK/wSPb2lgUWMhogBPv3qJ4+f78XpuTxn0thrgjYKUpGZJaGxaUcn9a2sYDycRRfGmjnavR8XrVgj6Le2Yp165SCyRQgCWzS1GFq+fjxJFgVhc567FpZQV+jBN+M4zpzl2tg+AlfOLqa0IEJ/BC1mCmTqJlEZliY/PPb6QWHz6637WQ5lI6mxaXkluwEVKM/jmj09wqWMEE9iwrNwybM2wueTMGDyl/2fYwYBst6imTwthUsrAxKTp4iDxhMbs6jzygy6SSZ2FjQV2i0OI3qGIBZUm7bYoinzjR8cZHY9jmvCphyx+4Ufvm4UkCTR3hvjus2cyuPt2rHfcAA3TxOmQ2b6rmd7BMKIo8IUPL6Iw10UqvXE3NF4zU2PWdANFERkOxRgOxREEgfwcFw71OklvwWpuUhWRu1dXoygSXf0THDvbx4GmbhJJjdyAi60rq0ikdEsx4JoE7JHTvRw904dpwiOb6li9sJSJaHLakX2jdI7fq7J5ZSWiKNDSNcqxc30caupB0wzKCn2sW1JOLJ6aUWXf73awaXkFG5ZXsGVlJfeuqeb3f2U1CxsLUFWJ823DdPZOZEScTNNElSUuto8wOBqlvNBLdVkASRJYUJ+PCZxtHpr2wBkmuJ0SlztDfOeZ0yiSSF7QxVd/ewsFeR503eRbT51kdDx2WwUuxXfD+zlViZauEN999jQC1ijU//bYAqLXbPrNgCkBK72QSFoNNk5VQpbF6x5/sYTG7JpcFjYWYJomB052MxFNcfLCIB294wBsXVVJjs8xbSSDKAgkkjrf/PEJwtEkDlXmix9fbAn83AQLRBQFYokUS+cU0VCZg2GY7D7ahaZZU5kGR6MWNlxbjUOdmlIS7O+uLgvwrT+8l6/9zlb+6jc28le/uZGP3Dcbj1vl1MUB/vY7RzL5POzMoaJIXOmfoKNnHL/XweyaXApz3dRWBIlEk5xtGZoxd6npFv3tqVcucvh0Lx6XYtWYXQov7W/l9cMd+DyO21pefVeOYN2wvMB/vm6NJjBNeGxrAysXlDAReYtGiGlrQKdFt69XFRDsPJfOllVVBHwOJiJJdh7pwOWQGQ5F2Xf8CqYJtRU5rJhfYh2vk4WOTKuy03RpkKdesWhOCxsL+Nj9sywBSVG8qQfwnjXVuJwyQ6Eoe493EfCqdPaOc+R0DwAL6gtYUJ9P9BqvJElW/vTYuT46e8cwsVT+ewfD/P7X9/K5P3qJ7gFL19CYFPlJIoRjKc61DiNKArOqrQcwL+hiYCTK5c5R1MnvmbxrooCmGfzzj08QjlpRcO9QhG8/1WTVfm9zdfVd6wtOq9V/8ycn+PrvbsXlVPj1jy+xdI91k5sildlHqtt5lflhkWE1FFma9tqUZpAXdLFpeQWJlNV88+VPLrN4cIY1S3gimsTvVrl/XQ27jnROs+Y0xen728+ydkkZjVW5fPrhebT3jM2IG6dgv5ROZbGPNYtKicatntw/+PwaBEFANwyC9kPh96rce1c1b57vR1CljPE7FIm27hBf+ovXcDsU/vvjC/jkQ3MRBdi8opL9J7pJpoxpAZRpP5lnm4eIxTUaq3ItRQlRpPXKGAPD0eseo6ZpoqoSXb3jDI9Gqa/MoenSID1DYfuYN9+fBmjdSJnj5/t5+tVLfPax+cyqycM0TRKpG99IwRbgEYGRcJyVC4rJC1rZ/JauEPGkjkOVp+XexuMam1dUUF0aIBJLkRd0UVbonYJ7ovEUkXiKlfNLqK8M0nJlLFPRuVo9sISTvvXkSf7mK5soyHFbqqY3wLDp6HfDsgoKcz2MRxIU5bqpKPJlHhDDrthE4xobllfw3e1nGBqNWRT7a6BHNKHx998/SlmRj03LK3hgXS2abvD7X9+HIquZoA3BMiLFxoFDo1FKCjzk57jQdINzrUPEk/oNTx2LaHC1dCqLwi31fdwRBmgZIfg8Ct/dfob1y8opL/IRS2g3fE8qZRBPpFAVEUyYX5/P5z+0CBNLpvf1wx0o0jVRsH0TJMkS+07XOr/91EmLVGnpm5FM6cyuzuXetTUEXA62rqrifOsJPM6p26LrVn/KziOdvHKgnQfX1xKaSKAq0g1hh8epsHV1lVX2i6b47jNnMhGrKFh6LsvnFrN+eQUl+V42LC3niR3nEYLCtGyAQ5EwDZOvfv8o8+vz8bgU7l9by4GT3Ty3p2UKpjPsh6ZnMExH7zhzavPQNINUSuf05aGbgjyTtzMNdd4JYcHbZoCWfsl04qluWH9vmlZxXZElhsfifOvJk/zVb2xE181M0ndK2sEwicZTfGbbPB5cX4tkk1vrK4L4PA48boXvP3uGExcGLCaOblhkSvu74gmd6lI/i2YVohkmZ1uG+OoPjllHj72XSc2grMDLygUlyDluNi6v4AfPnyOlGZnfM/m6FFniW0+dZOX8YlxOxU6ymzMGH+FoiqVzCmmosoKPw6d6+Mcn3sykMCylfI0jZ/pYsaAEURDYuqqKp169lIn6J3+/oRs4HTIdveN848fH+eNfW0s0nuKXf2Ehh0710jMQRkCw7oFuINj193Mtw8yrswSMhkIxmm38p+nGtN8300P0s15zRwQhFhlBJsfvIOhz2PjC2uSg10GO34Fqa47ouoHfrfLqoQ5eO9ROWZGXgFfFbZfirn6WE6/HwepFpTy6pYGH1teyaXkleUE3kViSf3v6FF//4XGcqpzxfl63So7fQcDrIKnpPLa5gZqyAB6Xws7DHThUq1QV9FqvKc7zMBSKceiU1QOxZE4Rd6+uIhq35MxyAg5b1iKdTpJo6x7j/zxzmryAi4DPMa3sN3lTPnLPLEoLvCiKxOuHO/B7VYI+a4/8HpXSAg8dPWOcujhIjt/B2qXlrFlYSiyeIuiz9i0tmp6uhfs9DrbvbuGVA+3kBVzMqy/gtz67wkpRyaL1+32OjDDRmeZBPG6F4gI33QNh+ociKLLVe50TcGQ65GaCPn6POu0a7jgPmGbCnLo0yD8+8SaGYdLRM47LqTAyFudfftqEyylz5vKQla8zTQQEZEnkGz8+QUfvOLIkcrF9xDpKBZOmiwP84xNvWmI6ab4aVjJ7OBTnTPMgzZ0h3E4lQ2wQEPjpqxc50NRN/3AkU4z/+hNvEkto7D/ZjUOVSaX0DGg3TB1FFvnJyxcYGY9busx2/fPJly/wxvErnG8bzkwXMgwTr0vlud0tqLJEwOdgeIbGHN0w8XpUzrUO8fUn3mQ8nODUpUEcijSF9mTYoO07z56muWs0U1nRdZPvP3eWgNfBlf6JKZUa06ZBff2Hx+nsG7dL1CYl+R6au0b55x8dJ6UZ9A5F8HlUjp8f4KvfP4bTIdN0cSBDjXtm52VOnB+guWt0msKEKFg9IT94/hw5fifdAxPXnY18y9Wz6qoyMxyJ89e/uZHHtzbyV/9+iG8/1WT1et6k601n++NJHYG0PrNkNTHHU5lcoGOSMrs1G8Q6Zk2wmtYdMlzzWTN9l6pIOB3ytHly0VgKzR6f5XEpROOpzKBpj0uZka0iCBbOjNpYNN08H46m0HUTRbH1Ua55Y9imUon2d820IrH0MBrwuNQZA5bJe4ed11QViXA0lZne5HYq17zHKrelRYbAUlXVbN0XAasRTJbETCO5iZWQdzms3xKNp9A0Y8pcumsdSyR2/Wt4q4yp0ESCL3xkEb/7udX81+uX+J2v7sHrcd5OPqAlopgmik4+gq2Ib6r2XDrSCvocdtBg9zVc81kzV1dm7oHweqybnPFWbjVTorrerDWru08ixyHZfDvr+n3XfBYzsGXSrM7rPajpz7jRa6bsHVf3KeBVp+7LNXg73SU42eumj+DJ90CSJu2xcZVYmt6b6/2+tAQcN3jNHRiEzAxkb2S4M3XUX++zbibVc6P/fivX/rPeezOnw618/8/6/Jn2zsLY5k3t8c1c27shffeuVEKyK7uyBphdWQPMruzKGmB23VFLnh79WG2IkphVH82u27Mku5V2plyifG3oHU9qjI4nrChIzyobZNdtMEDJ0i6MJ7VpudApBhiNa6ycV8Jv/dIKHA7pljuesiu7wOIYJhI6i2cVEo1r0w3QBDxuFYcqsWVlJQ9trM0q0GfX7TVCAWIxDUWV8LjVTFFAts5okTfP9ZFMXp29SxYCZtftXLbFeVwKp5sHkWw2uVBeVmyapqV6nq6bZld2vWN2aA+ZdKgSgiAhezwedF3D4xE/yHLL2fVuHcWkhewNJEnm/wJfy8wuufx/4wAAAABJRU5ErkJggg=="



# ============================================================================
# Safe HTML Renderer (Bypasses Markdown Indentation Code-Block Bug Completely)
# ============================================================================
def render_html(html_str: str) -> None:
    """Render raw HTML safely without Markdown ever turning indented tags into code blocks."""
    cleaned = "\n".join(line.lstrip() for line in html_str.splitlines() if line.strip())
    if hasattr(st, "html"):
        st.html(cleaned)
    else:
        st.markdown(cleaned, unsafe_allow_html=True)



def render_army_launch_splash(replay_token: int = 0) -> None:
    """Full-screen cinematic Indian Army emblem boot animation on launch."""
    render_html(
        f"""
        <div id="army-splash-{replay_token}" class="army-splash-overlay">
            <div class="splash-core">
                <div class="splash-ring-outer"></div>
                <div class="splash-ring-inner"></div>
                <img src="{ARMY_LOGO_DATA_URI}" alt="Indian Army Emblem" class="splash-emblem" />
            </div>
            <div class="splash-title">SAHAYAK-AI</div>
            <div class="splash-sub">INDIAN ARMED FORCES &amp; CAPF WELFARE INTELLIGENCE</div>
            <div class="splash-bar-track"><div class="splash-bar-fill"></div></div>
        </div>
        """
    )

def render_tactical_header() -> None:
    render_html(
        f"""
        <div class="cmd-header border-beam-box">
            <div style="display:flex; align-items:center; gap:0.85rem; position:relative; z-index:2;">
                <img src="{ARMY_LOGO_DATA_URI}" alt="Indian Army" style="height:40px; border-radius:7px; border:1.5px solid rgba(230,184,76,0.75); box-shadow:0 0 16px rgba(230,184,76,0.32);" />
                <div class="cmd-title">SAHAYAK-AI <span class="cmd-sub">| Regimental Welfare &amp; Stress Command</span></div>
            </div>
            <div class="cmd-badges" style="position:relative; z-index:2;">
                <span class="badge-gold">φ SOVEREIGN OLIVE</span>
                <span class="badge-live"><span class="pulse-dot"></span> ML + SHAP LIVE</span>
                <span class="badge-sec">🔒 SHA-256 ZERO-PII</span>
            </div>
        </div>
        <div class="telemetry-ticker">
            <div class="ticker-track">
                <span>● BATTALION TELEMETRY: 4 COMPANIES MONITORED</span>
                <span>★ GOLDEN RATIO THEME: #3EA36B • #E6B84C • #F2735B</span>
                <span>● PRIVACY LOCK: COMMANDER INDIVIDUAL PII = 0%</span>
                <span>★ COGNITIVE BIOMARKERS: PVT REFLEX + STROOP + BOX BREATHING</span>
                <span>● EXPLAINABLE AI: SHAP FEATURE ATTRIBUTION ONLINE</span>
                <span>● BATTALION TELEMETRY: 4 COMPANIES MONITORED</span>
                <span>★ GOLDEN RATIO THEME: #3EA36B • #E6B84C • #F2735B</span>
                <span>● PRIVACY LOCK: COMMANDER INDIVIDUAL PII = 0%</span>
            </div>
        </div>
        """
    )


def render_kpi_card(
    title: str,
    value: Any,
    subtitle: str = "",
    accent_color: str = "#38BDF8",
    badge_text: str = "",
    class_name: str = "",
) -> None:
    badge_html = (
        f"<span style='background:rgba(56,189,248,0.14); color:{accent_color}; padding:2px 8px; "
        f"border-radius:99px; font-size:0.7rem; font-weight:700;'>{badge_text}</span>"
        if badge_text
        else ""
    )
    render_html(
        f"""
        <div class="tactical-card {class_name}" style="border-top:3px solid {accent_color}; padding:1.15rem;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.35rem;">
                <span class="kpi-title">{title}</span>
                {badge_html}
            </div>
            <div class="kpi-val">{value}</div>
            <div class="kpi-sub">{subtitle}</div>
        </div>
        """
    )


def render_unit_strain_advisory(company: str, high_count: int, avg_duty: float) -> None:
    render_html(
        f"""
        <div class="recommendation-card priority-urgent">
            <strong class="adv-title" style="color:#EF4444; font-size:1rem;">⚠️ Unit-Level Strain Advisory: {company}</strong>
            <p class="body-muted" style="margin:0.4rem 0 0 0; font-size:0.9rem;">
                <strong>{company}</strong> currently shows the highest operational strain
                ({high_count} high-risk personnel, averaging <strong>{avg_duty:.1f} hrs/week</strong>).
                Consider macro-level duty roster rotation and staggered R&amp;R leave batching.
            </p>
        </div>
        """
    )


# ============================================================================
# Page Configuration & Tactical Dark-Navy CSS
# ============================================================================
st.set_page_config(
    page_title="SAHAYAK-AI | Personnel Welfare Monitor",
    layout="wide",
    initial_sidebar_state="expanded",
    page_icon="🛡️",
)

render_html(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"] {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }
        .stApp {
            background: radial-gradient(circle at 50% 0%, #0F172A 0%, #060B18 100%);
            color: #E2E8F0;
        }
        .stApp::before {
            content: '';
            position: fixed;
            inset: 0;
            background-image: radial-gradient(rgba(148, 163, 184, 0.14) 1px, transparent 1px);
            background-size: 32px 32px;
            pointer-events: none;
            z-index: 0;
        }
        .main .block-container {
            position: relative;
            z-index: 1;
            padding-top: 1.25rem;
        }
        #MainMenu { visibility: hidden; }
        footer { visibility: hidden; }
        [data-testid="stDeployButton"] { visibility: hidden; }
        header[data-testid="stHeader"] {
            background: transparent !important;
            visibility: visible !important;
            z-index: 998 !important;
        }
        [data-testid="stSidebarCollapsedControl"],
        [data-testid="collapsedControl"] {
            visibility: visible !important;
            z-index: 9999 !important;
            color: #38BDF8 !important;
        }
        .cmd-header {
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: center;
            gap: 0.75rem;
            background: rgba(15, 23, 42, 0.88);
            border: 1px solid rgba(56, 189, 248, 0.24);
            border-radius: 14px;
            padding: 0.9rem 1.25rem;
            margin-bottom: 1.2rem;
            position: relative;
            overflow: hidden;
        }
        .cmd-header::after {
            content: '';
            position: absolute;
            bottom: 0;
            left: 0;
            width: 100%;
            height: 2px;
            background: linear-gradient(90deg, transparent, #38BDF8, #10B981, transparent);
            background-size: 200% 100%;
            animation: shimmerLine 3.5s linear infinite;
        }
        .cmd-title {
            font-size: 1.2rem;
            font-weight: 800;
            color: #F8FAFC;
            letter-spacing: 0.03em;
        }
        .cmd-sub {
            font-weight: 400;
            color: #94A3B8;
            font-size: 0.9rem;
        }
        .cmd-badges {
            display: flex;
            gap: 0.6rem;
            flex-wrap: wrap;
        }
        .badge-live {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            background: rgba(16, 185, 129, 0.14);
            color: #34D399;
            border: 1px solid rgba(16, 185, 129, 0.3);
            padding: 4px 10px;
            border-radius: 99px;
            font-size: 0.72rem;
            font-weight: 700;
        }
        .badge-sec {
            display: inline-flex;
            align-items: center;
            gap: 5px;
            background: rgba(56, 189, 248, 0.12);
            color: #7DD3FC;
            border: 1px solid rgba(56, 189, 248, 0.28);
            padding: 4px 10px;
            border-radius: 99px;
            font-size: 0.72rem;
            font-weight: 700;
        }
        .pulse-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #10B981;
            display: inline-block;
            animation: pulseBeacon 2s infinite;
        }
        .tactical-card {
            background: rgba(17, 24, 39, 0.92);
            border: 1px solid rgba(148, 163, 184, 0.2);
            border-radius: 14px;
            padding: 1.25rem;
            margin-bottom: 0.85rem;
            transition: transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease;
        }
        .tactical-card:hover {
            transform: translateY(-4px);
            box-shadow: 0 10px 28px rgba(0, 0, 0, 0.35);
            border-color: rgba(56, 189, 248, 0.45);
        }
        .risk-pill {
            padding: 4px 12px;
            border-radius: 99px;
            font-size: 0.75rem;
            font-weight: 700;
            text-transform: uppercase;
            display: inline-block;
        }
        .risk-low { background: rgba(16,185,129,0.16); color: #34D399; border: 1px solid rgba(16,185,129,0.3); }
        .risk-moderate { background: rgba(245,158,11,0.16); color: #FBBF24; border: 1px solid rgba(245,158,11,0.3); }
        .risk-high { background: rgba(239,68,68,0.16); color: #F87171; border: 1px solid rgba(239,68,68,0.3); }
        .privacy-banner {
            background: rgba(16, 185, 129, 0.08);
            border: 1px solid rgba(16, 185, 129, 0.22);
            border-left: 4px solid #10B981;
            padding: 0.9rem 1rem;
            border-radius: 12px;
            color: #A7F3D0;
            font-size: 0.88rem;
            margin-bottom: 1rem;
        }
        .recommendation-card {
            border-left: 4px solid #10B981;
            padding: 1rem;
            margin: 0.7rem 0;
            border-radius: 0 12px 12px 0;
            border: 1px solid rgba(148, 163, 184, 0.16);
            background: rgba(16, 185, 129, 0.08);
            transition: transform 0.25s ease, box-shadow 0.25s ease;
        }
        .recommendation-card:hover {
            transform: translateY(-3px);
            box-shadow: 0 8px 22px rgba(0, 0, 0, 0.28);
        }
        .priority-preventive { border-left-color: #10B981; background: rgba(16, 185, 129, 0.1); }
        .priority-recommended { border-left-color: #F59E0B; background: rgba(245, 158, 11, 0.1); }
        .priority-urgent { border-left-color: #EF4444; background: rgba(239, 68, 68, 0.1); }
        @keyframes fadeSlideUp {
            from { opacity: 0.15; transform: translateY(14px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .stagger-1 { animation: fadeSlideUp 0.4s ease-out 0.03s both; }
        .stagger-2 { animation: fadeSlideUp 0.4s ease-out 0.09s both; }
        .stagger-3 { animation: fadeSlideUp 0.4s ease-out 0.15s both; }
        .stagger-4 { animation: fadeSlideUp 0.4s ease-out 0.21s both; }
        @keyframes pulseBeacon {
            0% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.6); }
            70% { box-shadow: 0 0 0 8px rgba(16, 185, 129, 0); }
            100% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }
        }
        @keyframes shimmerLine {
            0% { background-position: -200% 0; }
            100% { background-position: 200% 0; }
        }
        @keyframes fillBar {
            from { width: 0%; }
        }
        .stress-bar-fill {
            background: linear-gradient(90deg, #10B981 0%, #F59E0B 50%, #EF4444 100%);
            border-radius: 10px;
            height: 100%;
            animation: fillBar 0.7s cubic-bezier(0.16, 1, 0.3, 1) forwards;
        }
        section[data-testid="stSidebar"] {
            background: #0B1224;
            border-right: 1px solid rgba(148, 163, 184, 0.18);
        }
        .main-header {
            font-size: 1.35rem;
            font-weight: 800;
            color: #FFFFFF;
            letter-spacing: 0.02em;
        }
        .privacy-badge {
            display: inline-block;
            background: rgba(16, 185, 129, 0.14);
            color: #6EE7B7;
            padding: 3px 9px;
            border-radius: 8px;
            font-size: 0.7rem;
            font-weight: 600;
            border: 1px solid rgba(16, 185, 129, 0.25);
        }


        .kpi-title { color: #94A3B8; font-size: 0.76rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; }
        .kpi-val { font-size: 1.75rem; font-weight: 800; color: #F8FAFC; line-height: 1.2; }
        .kpi-sub { font-size: 0.8rem; color: #94A3B8; margin-top: 0.25rem; }
        .body-muted { color: #CBD5E1; }
        .page-title { margin: 0; color: #F8FAFC; }
        .page-sub { color: #94A3B8; margin-top: 0.25rem; }
        .section-title { color: #F8FAFC; }
        .mobile-shell { background: #0F172A; border: 1px solid rgba(56,189,248,0.28); border-radius: 18px; padding: 16px 20px; margin-bottom: 1rem; box-shadow: 0 8px 28px rgba(0,0,0,0.35); }
        .mini-tile { background: __G_BOX_BG__; border: 1px solid __G_BORDER__; border-radius: 10px; padding: 0.75rem 0.5rem; text-align: center; }
        .mini-tile-lbl { font-size: 0.68rem; color: #94A3B8; text-transform: uppercase; }


        /* === V6 SOVEREIGN OLIVE & REGIMENTAL GOLD OVERRIDE + VISIBLE MOTIONS === */
        .stApp {
            background: radial-gradient(circle at 50% -10%, #12261B 0%, #070D0A 68%, #040806 100%) !important;
        }
        .stApp::before {
            background-image: radial-gradient(rgba(62, 163, 107, 0.22) 1.2px, transparent 1.2px) !important;
            background-size: 28px 28px !important;
            animation: gridDrift 22s linear infinite;
        }
        @keyframes gridDrift {
            0% { background-position: 0px 0px; }
            100% { background-position: 56px 56px; }
        }
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0B1710 0%, #070D0A 100%) !important;
            border-right: 1px solid rgba(230, 184, 76, 0.22) !important;
        }
        .cmd-header {
            background: rgba(11, 23, 16, 0.92) !important;
            border: 1px solid rgba(230, 184, 76, 0.35) !important;
            margin-bottom: 0.55rem !important;
        }
        .cmd-header::after {
            background: linear-gradient(90deg, transparent, #E6B84C, #3EA36B, #F2735B, transparent) !important;
            height: 2.5px !important;
        }

        /* Orbiting Border-Beam Glow (21st.dev / ReactBits Signature Effect) */
        .border-beam-box::before {
            content: '';
            position: absolute;
            top: -50%; left: -50%;
            width: 200%; height: 200%;
            background: conic-gradient(from 0deg, transparent 0deg, transparent 275deg, rgba(230,184,76,0.55) 315deg, rgba(62,163,107,0.75) 345deg, transparent 360deg);
            animation: spinBeam 5.5s linear infinite;
            pointer-events: none;
            z-index: 0;
            opacity: 0.45;
        }
        @keyframes spinBeam { to { transform: rotate(360deg); } }

        /* Live Scrolling Telemetry Ticker */
        .telemetry-ticker {
            width: 100%;
            overflow: hidden;
            background: rgba(24, 62, 41, 0.42);
            border: 1px solid rgba(62, 163, 107, 0.28);
            border-radius: 10px;
            padding: 6px 0;
            margin-bottom: 1.1rem;
            white-space: nowrap;
        }
        .ticker-track {
            display: inline-flex;
            gap: 2.8rem;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.09em;
            color: #9ECFA9;
            animation: tickerScroll 26s linear infinite;
        }
        .ticker-track span:nth-child(even) { color: #E6B84C; }
        @keyframes tickerScroll {
            0% { transform: translateX(0); }
            100% { transform: translateX(-50%); }
        }

        .tactical-card {
            background: linear-gradient(155deg, rgba(24, 62, 41, 0.34), rgba(9, 17, 13, 0.94)) !important;
            border: 1px solid rgba(62, 163, 107, 0.28) !important;
        }
        .tactical-card:hover {
            border-color: #E6B84C !important;
            box-shadow: 0 12px 30px rgba(230, 184, 76, 0.16) !important;
        }
        .privacy-banner {
            background: rgba(24, 62, 41, 0.36) !important;
            border: 1px solid rgba(62, 163, 107, 0.35) !important;
            border-left: 4px solid #E6B84C !important;
            color: #D6F0DC !important;
        }
        .army-splash-overlay {
            background: radial-gradient(circle at 50% 45%, #162E20 0%, #070D0A 75%) !important;
        }
        .splash-ring-outer { border-top-color: #E6B84C !important; border-right-color: #3EA36B !important; }
        .splash-bar-fill { background: linear-gradient(90deg, #3EA36B, #E6B84C, #F2735B) !important; }
        .orb-1 { background: rgba(62, 163, 107, 0.24) !important; }
        .orb-2 { background: rgba(230, 184, 76, 0.20) !important; }
        @media (prefers-reduced-motion: reduce) {
            .stApp::before, .border-beam-box::before, .ticker-track { animation: none !important; }
        }

        /* Golden Ratio Theme Accents */
        .badge-gold {
            display: inline-flex;
            align-items: center;
            gap: 5px;
            background: rgba(242, 200, 78, 0.14);
            color: #F2C84E;
            border: 1px solid rgba(242, 200, 78, 0.38);
            padding: 4px 10px;
            border-radius: 99px;
            font-size: 0.72rem;
            font-weight: 700;
        }
        .cmd-header {
            border: 1px solid rgba(67, 204, 209, 0.28) !important;
        }
        .cmd-header::after {
            background: linear-gradient(90deg, transparent, #43CCD1, #F2C84E, transparent) !important;
        }

        /* Cinematic Indian Army Launch Splash Overlay */
        .army-splash-overlay {
            position: fixed;
            inset: 0;
            z-index: 99999;
            background: radial-gradient(circle at 50% 45%, #121C2B 0%, #0B0F17 75%);
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: 14px;
            pointer-events: none;
            animation: splashExit 0.65s cubic-bezier(0.22, 1, 0.36, 1) 3N.25s forwards;
        }
        .splash-core {
            position: relative;
            width: 196px;
            height: 196px;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .splash-ring-outer {
            position: absolute;
            inset: 0;
            border-radius: 50%;
            border: 2px solid rgba(242, 200, 78, 0.25);
            border-top-color: #F2C84E;
            border-right-color: #43CCD1;
            animation: spinSlow 2.4s linear infinite;
        }
        .splash-ring-inner {
            position: absolute;
            inset: 14px;
            border-radius: 50%;
            border: 1px dashed rgba(67, 204, 209, 0.45);
            animation: spinReverse 3.2s linear infinite;
        }
        .splash-emblem {
            width: 122px;
            border-radius: 10px;
            border: 1.5px solid rgba(242, 200, 78, 0.7);
            box-shadow: 0 0 36px rgba(242, 200, 78, 0.35);
            animation: emblemReveal 0.75s cubic-bezier(0.22, 1, 0.36, 1) 0.1s both;
        }
        .splash-title {
            font-size: 1.85rem;
            font-weight: 800;
            letter-spacing: 0.22em;
            color: #F2C84E;
            animation: emblemReveal 0.6s ease-out 0.3s both;
        }
        .splash-sub {
            font-size: 0.78rem;
            font-weight: 600;
            letter-spacing: 0.16em;
            color: #99CDCF;
            text-align: center;
            animation: emblemReveal 0.6s ease-out 0.45s both;
        }
        .splash-bar-track {
            width: 240px;
            height: 4px;
            background: rgba(26, 78, 80, 0.6);
            border-radius: 99px;
            overflow: hidden;
            margin-top: 6px;
        }
        .splash-bar-fill {
            height: 100%;
            background: linear-gradient(90deg, #43CCD1, #F2C84E);
            animation: splashLoad 1.95s cubic-bezier(0.22, 1, 0.36, 1) 0.2s both;
        }
        @keyframes spinSlow { to { transform: rotate(360deg); } }
        @keyframes spinReverse { to { transform: rotate(-360deg); } }
        @keyframes emblemReveal {
            from { opacity: 0; transform: scale(0.92) translateY(10px); }
            to { opacity: 1; transform: scale(1) translateY(0); }
        }
        @keyframes splashLoad {
            from { width: 0%; }
            to { width: 100%; }
        }
        @keyframes splashExit {
            0% { opacity: 1; visibility: visible; }
            100% { opacity: 0; visibility: hidden; }
        }
        @media (prefers-reduced-motion: reduce) {
            .splash-ring-outer, .splash-ring-inner { animation: none !important; }
            .army-splash-overlay { animation: splashExit 0.3s ease 0.6s forwards !important; }
        }

    </style>
    """
)


if "splash_count" not in st.session_state:
    st.session_state.splash_count = 1
    st.session_state.play_splash = True

if st.session_state.get("play_splash", False):
    render_army_launch_splash(st.session_state.splash_count)
    st.session_state.play_splash = False

# Render Tactical Header
render_tactical_header()


# ============================================================================
# Sidebar Controls & Role Selection
# ============================================================================
with st.sidebar:
    render_html(
        """
        <div class="main-header">🛡️ SAHAYAK-AI<br>
        <small style="font-size:0.75rem; color:#94A3B8; font-weight:500;">Privacy-First Predictive Welfare Monitor</small></div>
        <div style="margin-top:0.5rem; margin-bottom:0.8rem;">
            <span class="privacy-badge">✓ Offline ML</span>
            <span class="privacy-badge">✓ SHAP XAI</span>
            <span class="privacy-badge">✓ Zero Cloud</span>
        </div>
        """
    )

    st.markdown("---")
    st.markdown("#### 🎨 Appearance & Motion")
    if "theme_mode" not in st.session_state:
        st.session_state.theme_mode = "Tactical Dark"
    theme_mode = st.segmented_control(
        "Theme",
        ["Tactical Dark", "Parade Light"],
        default=st.session_state.theme_mode,
        key="theme_toggle_ctrl",
        label_visibility="collapsed",
    ) if hasattr(st, "segmented_control") else st.radio(
        "Theme",
        ["Tactical Dark", "Parade Light"],
        horizontal=True,
        key="theme_toggle_ctrl",
        label_visibility="collapsed",
    )
    if theme_mode:
        st.session_state.theme_mode = theme_mode
    is_light = st.session_state.theme_mode == "Parade Light"

    st.markdown("#### 🔐 Demo Role Selector")
    ROLE_OPTIONS = [
        "Command Overview — Interactive Hero & Bento",
        "Personnel (Jawan) — Mobile Self-Check-In",
        "Cognitive Game Zone — Gamified Stress Check",
        "Commander — Unit Readiness & What-If Simulator",
        "Welfare Officer — Pseudonymized Triage & Alerts",
        "System Audit — ML Performance, SHAP & Research",
    ]
    if "role_selector_radio" not in st.session_state:
        st.session_state["role_selector_radio"] = ROLE_OPTIONS[0]

    def navigate_to(target_role: str):
        st.session_state["role_selector_radio"] = target_role

    role = st.radio(
        "Select View",
        ROLE_OPTIONS,
        key="role_selector_radio",
        label_visibility="collapsed",
    )

    if st.button("🎬 Replay Army Launch Intro", width="stretch"):
        st.session_state.splash_count += 1
        st.session_state.play_splash = True
        st.rerun()

    st.markdown("---")
    st.markdown("#### 🛡️ Active Privacy Guarantee")
    if "Personnel" in role:
        st.success("Submit PSS-10 & view private self-care feedback.")
        st.info("Identity hashed via SHA-256. Commanders never see your answers.")
    elif "Game Zone" in role:
        st.success("Objective 30-second cognitive games bypass self-report stigma.")
        st.info("Measures reaction-time drift & Stroop cognitive interference locally.")
    elif "Commander" in role:
        st.warning("Aggregated-only view. Individual IDs & PSS-10 scores are cryptographically locked.")
    elif "Welfare Officer" in role:
        st.info("Pseudonymized tokens + SHAP explanations + non-punitive intervention logging.")
    else:
        st.info("Auditable ML metrics, Global SHAP drivers & peer-reviewed citations.")


# ============================================================================
# Dynamic Theme (Tactical Dark / Parade Light) + Aurora BG + Button Motions + Sleek Scrollbars
# ============================================================================
PLOTLY_FONT_COLOR = "#0F172A" if is_light else "#E2E8F0"
PLOTLY_TICK_COLOR = "#1E293B" if is_light else "#CBD5E1"
PLOTLY_GRID_COLOR = "rgba(15, 23, 42, 0.10)" if is_light else "rgba(148, 163, 184, 0.14)"
PLOTLY_PAPER_BG = "rgba(255, 255, 255, 0.90)" if is_light else "rgba(0, 0, 0, 0)"
PLOTLY_PLOT_BG = "rgba(255, 255, 255, 0.0)" if is_light else "rgba(0, 0, 0, 0)"

if is_light:
    render_html(
        """
        <style>
            .stApp {
                background: radial-gradient(circle at 20% 0%, #EDF3EE 0%, #F6F5F0 55%, #FAF3E0 100%) !important;
                color: #0F172A !important;
            }
            .stApp::before {
                background-image: radial-gradient(rgba(26, 78, 80, 0.14) 1px, transparent 1px) !important;
            }
            section[data-testid="stSidebar"] {
                background: #FFFFFF !important;
                border-right: 1px solid rgba(26, 78, 80, 0.16) !important;
            }
            section[data-testid="stSidebar"] p,
            section[data-testid="stSidebar"] span,
            section[data-testid="stSidebar"] label,
            section[data-testid="stSidebar"] h4 { color: #0F172A !important; }
            .main-header { color: #0F172A !important; }

            /* Header, Cards, Titles, Tiles */
            .cmd-header {
                background: rgba(255, 255, 255, 0.94) !important;
                border: 1px solid rgba(26, 78, 80, 0.22) !important;
                box-shadow: 0 8px 24px rgba(15, 23, 42, 0.06) !important;
            }
            .cmd-title, .page-title, .section-title, .kpi-val { color: #0F172A !important; }
            .cmd-sub, .page-sub, .kpi-title, .kpi-sub, .mini-tile-lbl { color: #475569 !important; }
            .body-muted { color: #334155 !important; }
            .tactical-card, .mobile-shell, .mini-tile {
                background: #FFFFFF !important;
                border: 1px solid rgba(26, 78, 80, 0.18) !important;
                box-shadow: 0 6px 20px rgba(15, 23, 42, 0.06) !important;
                color: #0F172A !important;
            }
            .telemetry-ticker { background: rgba(24, 62, 41, 0.09) !important; border-color: rgba(24, 62, 41, 0.22) !important; }
            .ticker-track { color: #183E29 !important; }
            .ticker-track span:nth-child(even) { color: #9A6F0C !important; }
            .privacy-banner {
                background: rgba(24, 62, 41, 0.08) !important;
                border: 1px solid rgba(26, 78, 80, 0.22) !important;
                border-left: 4px solid #1A4E50 !important;
                color: #0F3D3E !important;
            }
            .recommendation-card {
                background: #FFFFFF !important;
                border: 1px solid rgba(15, 23, 42, 0.14) !important;
                color: #0F172A !important;
            }
            .recommendation-card p { color: #334155 !important; }
            .badge-gold { background: rgba(184, 137, 30, 0.14) !important; color: #8A6108 !important; border-color: rgba(184, 137, 30, 0.4) !important; }
            .badge-live { background: rgba(16, 185, 129, 0.12) !important; color: #047857 !important; }
            .badge-sec { background: rgba(2, 132, 199, 0.10) !important; color: #0369A1 !important; }

            /* Native Streamlit Widgets (Fixes Black-on-Black Inputs, Selects, Buttons, Expanders, Forms) */
            h1, h2, h3, h4, h5, label, .stMarkdown p, .stCaption, [data-testid="stWidgetLabel"] p {
                color: #0F172A !important;
            }
            input, textarea,
            [data-baseweb="input"] > div,
            [data-baseweb="textarea"] > div,
            [data-baseweb="select"] > div {
                background-color: #FFFFFF !important;
                color: #0F172A !important;
                border-color: #CBD5E1 !important;
            }
            [data-baseweb="select"] span, [data-baseweb="select"] svg {
                color: #0F172A !important;
                fill: #0F172A !important;
            }
            .stButton > button[kind="secondary"],
            .stDownloadButton > button {
                background-color: #FFFFFF !important;
                color: #0F172A !important;
                border: 1px solid #CBD5E1 !important;
            }
            .stButton > button[kind="primary"] {
                background: linear-gradient(135deg, #1A4E50, #236B6E) !important;
                color: #FFFFFF !important;
                border: 1px solid #1A4E50 !important;
            }
            [data-testid="stExpander"] {
                background-color: #FFFFFF !important;
                border: 1px solid #CBD5E1 !important;
                border-radius: 12px !important;
            }
            [data-testid="stExpander"] summary, [data-testid="stExpander"] p {
                color: #0F172A !important;
            }
            [data-testid="stForm"] {
                background-color: #FFFFFF !important;
                border: 1px solid #CBD5E1 !important;
                border-radius: 12px !important;
                padding: 1rem !important;
            }
            [data-testid="stAlert"],
            [data-testid="stAlert"] > div,
            [data-testid="stAlertContainer"],
            div[role="alert"] {
                background-color: #EDF7F1 !important;
                border: 1px solid rgba(24, 62, 41, 0.25) !important;
                border-radius: 12px !important;
                color: #0F172A !important;
            }
            [data-testid="stAlert"] p,
            [data-testid="stAlertContainer"] p,
            div[role="alert"] p { color: #0F172A !important; font-weight: 500 !important; }
            [data-testid="stFileUploader"] section {
                background-color: #F8FAFC !important;
                border-color: #94A3B8 !important;
                color: #0F172A !important;
            }
            /* Fix Segmented Control Pills in Light Mode (No Black-on-Black!) */
            [data-testid="stSegmentedControl"] button,
            [data-baseweb="button-group"] button {
                background-color: #EEF2F6 !important;
                color: #0F172A !important;
                border: 1px solid #CBD5E1 !important;
            }
            [data-testid="stSegmentedControl"] button p,
            [data-baseweb="button-group"] button p {
                color: #0F172A !important;
            }
            [data-testid="stSegmentedControl"] button[aria-pressed="true"],
            [data-testid="stSegmentedControl"] button[kind="segmented_controlActive"],
            [data-baseweb="button-group"] button[aria-pressed="true"] {
                background-color: #183E29 !important;
                color: #FFFFFF !important;
                border-color: #183E29 !important;
            }
            [data-testid="stSegmentedControl"] button[aria-pressed="true"] p,
            [data-testid="stSegmentedControl"] button[kind="segmented_controlActive"] p,
            [data-baseweb="button-group"] button[aria-pressed="true"] p {
                color: #FFFFFF !important;
            }
            /* Dropdown popovers in Light Mode */
            [data-baseweb="popover"], [data-baseweb="menu"], ul[role="listbox"] {
                background-color: #FFFFFF !important;
                color: #0F172A !important;
            }
            ul[role="listbox"] li { color: #0F172A !important; }
            /* Plotly chart container crisp border in Light Mode */
            [data-testid="stPlotlyChart"] {
                background: rgba(255, 255, 255, 0.86) !important;
                border: 1px solid rgba(24, 62, 41, 0.14) !important;
                border-radius: 14px !important;
                padding: 8px !important;
            }
        </style>
        """
    )

# Sleek Custom Scrollbars + Ambient Floating Aurora + Button Micro-Interactions (Both Modes)
render_html(
    f"""
    <div class="ambient-orb orb-1"></div>
    <div class="ambient-orb orb-2"></div>
    <style>
        /* Sleek Custom Scrollbar */
        ::-webkit-scrollbar {{ width: 7px; height: 7px; }}
        ::-webkit-scrollbar-track {{ background: transparent; }}
        ::-webkit-scrollbar-thumb {{
            background: {"rgba(26,78,80,0.32)" if is_light else "rgba(67,204,209,0.35)"};
            border-radius: 99px;
        }}
        ::-webkit-scrollbar-thumb:hover {{
            background: {"rgba(184,137,30,0.65)" if is_light else "rgba(242,200,78,0.75)"};
        }}

        /* Ambient GPU-Composited Floating Orbs */
        .ambient-orb {{
            position: fixed;
            border-radius: 50%;
            filter: blur(90px);
            pointer-events: none;
            z-index: 0;
            will-change: transform;
        }}
        .orb-1 {{
            width: 420px; height: 420px;
            top: -120px; right: -80px;
            background: {"rgba(67, 204, 209, 0.16)" if is_light else "rgba(67, 204, 209, 0.10)"};
            animation: auroraDrift1 14s ease-in-out infinite alternate;
        }}
        .orb-2 {{
            width: 360px; height: 360px;
            bottom: -100px; left: 12%;
            background: {"rgba(242, 200, 78, 0.18)" if is_light else "rgba(242, 200, 78, 0.08)"};
            animation: auroraDrift2 18s ease-in-out infinite alternate;
        }}
        @keyframes auroraDrift1 {{
            0% {{ transform: translate3d(0, 0, 0) scale(1); }}
            100% {{ transform: translate3d(-45px, 35px, 0) scale(1.12); }}
        }}
        @keyframes auroraDrift2 {{
            0% {{ transform: translate3d(0, 0, 0) scale(1); }}
            100% {{ transform: translate3d(55px, -30px, 0) scale(1.08); }}
        }}

        /* Interactive Streamlit Button Motions (Lift + Glow + Glare Sheen) */
        .stButton > button {{
            position: relative !important;
            overflow: hidden !important;
            border-radius: 12px !important;
            font-weight: 700 !important;
            transition: transform 0.2s cubic-bezier(0.22, 1, 0.36, 1),
                        box-shadow 0.2s ease,
                        border-color 0.2s ease !important;
        }}
        .stButton > button:hover {{
            transform: translateY(-2px) !important;
            box-shadow: 0 8px 22px {"rgba(26, 78, 80, 0.18)" if is_light else "rgba(67, 204, 209, 0.24)"} !important;
            border-color: {"#1A4E50" if is_light else "#F2C84E"} !important;
        }}
        .stButton > button:active {{
            transform: translateY(0px) scale(0.98) !important;
        }}
        .stButton > button::after {{
            content: '';
            position: absolute;
            top: 0; left: -120%;
            width: 60%; height: 100%;
            background: linear-gradient(90deg, transparent, rgba(255,255,255,0.22), transparent);
            transform: skewX(-20deg);
            transition: left 0.55s ease;
            pointer-events: none;
        }}
        .stButton > button:hover::after {{
            left: 140%;
        }}
        @media (prefers-reduced-motion: reduce) {{
            .ambient-orb {{ animation: none !important; }}
            .stButton > button, .stButton > button::after {{ transition: none !important; }}
        }}
    </style>
    """
)

# ============================================================================
# ML Model & DB Loading
# ============================================================================
@st.cache_resource
def load_model_artifacts():
    model_path = os.path.join(REPO_ROOT, "ml", "artifacts", "stress_model.joblib")
    explainer_path = os.path.join(REPO_ROOT, "ml", "artifacts", "explainer.joblib")
    metrics_path = os.path.join(REPO_ROOT, "ml", "artifacts", "metrics.json")

    model = joblib.load(model_path)
    explainer = joblib.load(explainer_path)
    with open(metrics_path, "r", encoding="utf-8") as f:
        metrics = json.load(f)
    return model, explainer, metrics


model, explainer, metrics = load_model_artifacts()
init_db(DEFAULT_DB_PATH)

FEATURE_COLS = [
    "weekly_duty_hours",
    "days_since_last_leave",
    "leave_requests_denied",
    "hard_posting_months",
    "night_shift_ratio",
    "transfers_3yr",
    "family_separation_months",
    "sleep_hours_avg",
    "pss10_score",
]

FEATURE_NAMES_MAP = {
    "weekly_duty_hours": "Weekly Duty Hours",
    "days_since_last_leave": "Days Since Last Leave",
    "leave_requests_denied": "Denied Leave Requests",
    "hard_posting_months": "Hard Posting Tenure (Mos)",
    "night_shift_ratio": "Night Shift Ratio",
    "transfers_3yr": "Transfers in 3 Years",
    "family_separation_months": "Family Separation (Mos)",
    "sleep_hours_avg": "Average Sleep Hours",
    "pss10_score": "PSS-10 Stress Score",
}


def predict_risk(row: pd.Series) -> tuple:
    X = row[FEATURE_COLS].to_frame().T.copy()
    if pd.isna(row.get("pss10_score", None)):
        X["pss10_score"] = 17.0
    for c in FEATURE_COLS:
        X[c] = pd.to_numeric(X[c], errors="coerce").fillna(0.0)

    probs = model.predict_proba(X)[0]
    risk_index = round((0.0 * probs[0] + 0.5 * probs[1] + 1.0 * probs[2]) * 100, 1)
    pred_tier = ["Low", "Moderate", "High"][int(np.argmax(probs))]
    return risk_index, pred_tier


def predict_batch(df_in: pd.DataFrame) -> pd.DataFrame:
    X = df_in[FEATURE_COLS].copy()
    X["pss10_score"] = pd.to_numeric(X["pss10_score"], errors="coerce").fillna(17.0)
    for c in FEATURE_COLS:
        X[c] = pd.to_numeric(X[c], errors="coerce").fillna(0.0)
    probs = model.predict_proba(X)
    out = df_in.copy()
    out["pred_risk_score"] = np.round((0.5 * probs[:, 1] + 1.0 * probs[:, 2]) * 100, 1)
    tier_labels = np.array(["Low", "Moderate", "High"])
    out["pred_risk_tier"] = tier_labels[np.argmax(probs, axis=1)]
    return out


def get_shap_drivers(row: pd.Series) -> List[Dict]:
    X = row[FEATURE_COLS].to_frame().T.copy()
    if pd.isna(row.get("pss10_score", None)):
        X["pss10_score"] = 17.0
    for c in FEATURE_COLS:
        X[c] = pd.to_numeric(X[c], errors="coerce").fillna(0.0)

    shap_vals = explainer(X)
    vals = shap_vals.values if hasattr(shap_vals, "values") else shap_vals

    if isinstance(vals, list):
        high_risk_shap = np.array(vals[2])[0]
    elif vals.ndim == 3:
        high_risk_shap = vals[0, :, 2]
    elif vals.ndim == 2:
        high_risk_shap = vals[0, :]
    else:
        high_risk_shap = vals

    drivers = []
    for col, shap_val in zip(FEATURE_COLS, high_risk_shap):
        drivers.append(
            {
                "feature": col,
                "feature_name": FEATURE_NAMES_MAP.get(col, col),
                "shap_value": float(shap_val),
                "raw_value": float(row.get(col, 0) or 0),
            }
        )
    drivers.sort(key=lambda x: abs(x["shap_value"]), reverse=True)
    return drivers


# ============================================================================
# View 0: Command Overview — Interactive Kinetic Hero + 4-Card Bento Reveal
# ============================================================================
if "Command Overview" in role:
    hero_bento_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');
  :root {{
    --bg: {'#FBFBF8' if is_light else '#08110C'};
    --card-bg: {'linear-gradient(155deg, rgba(62,163,107,0.08), rgba(255,255,255,0.98))' if is_light else 'linear-gradient(155deg, rgba(24, 62, 41, 0.42), rgba(7, 13, 10, 0.97))'};
    --text-main: {'#112218' if is_light else '#F4F9F5'};
    --text-muted: {'#3F5A4A' if is_light else '#9ECFA9'};
    --main: {'#183E29' if is_light else '#3EA36B'};
    --accent: {'#B58420' if is_light else '#E6B84C'};
    --coral: #F2735B;
    --light: #9ECFA9;
    --dark: #183E29;
    --hero-cyan: {'#183E29' if is_light else '#E6B84C'};
  }}
  html, body {{ overflow: hidden !important; scrollbar-width: none; -ms-overflow-style: none; }}
  ::-webkit-scrollbar {{ display: none !important; }}
  * {{ box-sizing: border-box; font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }}
  body {{ margin: 0; background: transparent; color: #F8FAFC; overflow-x: hidden; }}

  /* 1. Interactive Kinetic Hero Container */
  .hero-shell {{
    position: relative;
    background: var(--bg);
    border: 1px solid rgba(67, 204, 209, 0.24);
    border-radius: 20px;
    padding: 40px 36px 36px 36px;
    overflow: hidden;
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.45);
  }}
  #kineticCanvas {{
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
    z-index: 1;
  }}
  .hero-content {{
    position: relative;
    z-index: 2;
    max-width: 780px;
  }}
  .hero-eyebrow {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 6px 14px;
    border-radius: 99px;
    background: rgba(26, 78, 80, 0.55);
    border: 1px solid rgba(242, 200, 78, 0.4);
    color: var(--accent);
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-bottom: 18px;
  }}
  .hero-title {{
    margin: 0;
    font-size: clamp(28px, 4.2vw, 46px);
    font-weight: 900;
    line-height: 1.15;
    color: var(--text-main);
    letter-spacing: -0.02em;
    -webkit-font-smoothing: antialiased;
  }}
  .phrase-wrap {{
    position: relative;
    display: inline-block;
    color: var(--accent);
  }}
  /* 3. Hand-drawn SVG Underline (stroke-dashoffset 0.7s ease-in-out, 0.25s delay) */
  .hero-underline {{
    position: absolute;
    left: 0;
    bottom: -10px;
    width: 100%;
    height: 14px;
    overflow: visible;
    pointer-events: none;
  }}
  .hero-underline path {{
    fill: none;
    stroke: var(--hero-cyan);
    stroke-width: 3.5;
    stroke-linecap: round;
    stroke-dasharray: 420;
    stroke-dashoffset: 420;
    animation: drawStroke 0.7s ease-in-out 0.25s forwards;
  }}
  @keyframes drawStroke {{
    to {{ stroke-dashoffset: 0; }}
  }}
  .hero-desc {{
    margin: 24px 0 28px 0;
    font-size: 15.5px;
    line-height: 1.65;
    color: var(--text-muted);
    max-width: 650px;
  }}
  .cta-row {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 14px;
  }}
  /* Primary CTA Micro-Interaction: +2px up in 0.2s, arrow +4px right, instant reset */
  .cta-primary {{
    display: inline-flex;
    align-items: center;
    gap: 10px;
    padding: 13px 24px;
    border-radius: 12px;
    border: 1px solid rgba(242, 200, 78, 0.65);
    background: linear-gradient(135deg, var(--accent), #D8A932);
    color: #0B0F17;
    font-weight: 800;
    font-size: 14.5px;
    cursor: pointer;
    text-decoration: none;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
    box-shadow: 0 8px 24px rgba(242, 200, 78, 0.24);
  }}
  .cta-primary .cta-arrow {{
    display: inline-block;
    transition: transform 0.2s ease;
  }}
  .cta-primary:hover {{
    transform: translateY(-2px);
    box-shadow: 0 12px 28px rgba(242, 200, 78, 0.36);
  }}
  .cta-primary:hover .cta-arrow {{
    transform: translateX(4px);
  }}
  .palette-pill-row {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 8px 14px;
    border-radius: 12px;
    background: rgba(15, 23, 42, 0.8);
    border: 1px solid rgba(153, 205, 207, 0.2);
    font-size: 11.5px;
    color: var(--light);
  }}
  .swatch {{
    width: 12px; height: 12px; border-radius: 50%; display: inline-block;
    border: 1px solid rgba(255,255,255,0.25);
  }}

  /* 2. Scroll-Triggered 4-Card Bento Grid */
  .bento-head {{
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    margin: 34px 0 16px 2px;
  }}
  .bento-head h2 {{
    margin: 0; font-size: 18px; font-weight: 800; color: var(--text-main); letter-spacing: 0.02em;
  }}
  .bento-head span {{
    font-size: 12px; color: var(--light);
  }}
  .bento-grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 16px;
  }}
  @media (max-width: 720px) {{
    .bento-grid {{ grid-template-columns: 1fr; }}
    .hero-shell {{ padding: 36px 20px 32px 20px; }}
  }}
  .bento-card {{
    background: var(--card-bg);
    border: 1px solid rgba(67, 204, 209, 0.22);
    border-radius: 16px;
    padding: 22px;
    opacity: 0;
    transform: translateY(24px);
    transition: transform 0.55s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.55s cubic-bezier(0.22, 1, 0.36, 1);
    will-change: transform, opacity;
  }}
  .bento-card.revealed {{
    opacity: 1;
    transform: translateY(0);
  }}
  .bento-card:hover {{
    border-color: var(--accent);
    box-shadow: 0 12px 30px rgba(56, 189, 248, 0.14);
    transform: translateY(-4px);
  }}
  .bento-card[data-idx="0"] {{ transition-delay: 0.00s; }}
  .bento-card[data-idx="1"] {{ transition-delay: 0.08s; }}
  .bento-card[data-idx="2"] {{ transition-delay: 0.16s; }}
  .bento-card[data-idx="3"] {{ transition-delay: 0.24s; }}
  .bento-tag {{
    display: inline-block;
    font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.07em;
    padding: 3px 10px; border-radius: 99px; margin-bottom: 10px;
    background: rgba(67, 204, 209, 0.14); color: var(--main); border: 1px solid rgba(67, 204, 209, 0.3);
  }}
  .bento-tag.gold {{
    background: rgba(242, 200, 78, 0.14); color: var(--accent); border-color: rgba(242, 200, 78, 0.35);
  }}
  .bento-card h3 {{
    margin: 0 0 8px 0; font-size: 17px; font-weight: 800; color: var(--text-main);
  }}
  .bento-card p {{
    margin: 0; font-size: 13.5px; line-height: 1.55; color: var(--text-muted);
  }}

  @media (prefers-reduced-motion: reduce) {{
    .hero-underline path {{
      animation: none;
      stroke-dashoffset: 0;
    }}
    .bento-card {{
      transform: none !important;
      transition: opacity 0.35s ease !important;
    }}
    .cta-primary, .cta-primary .cta-arrow {{
      transition: none !important;
    }}
  }}
</style>
</head>
<body>
  <section class="hero-shell" id="heroShell">
    <canvas id="kineticCanvas" aria-hidden="true"></canvas>
    <div class="hero-content">
      <div class="hero-eyebrow">
        <img src="{ARMY_LOGO_DATA_URI}" alt="Emblem" style="height:18px; border-radius:3px;" />
        SAHAYAK-AI • DEFENCE WELFARE COMMAND
      </div>
      <h1 class="hero-title">
        Early Stress Detection Through<br />
        <span class="phrase-wrap">
          Proactive Welfare Intelligence
          <svg class="hero-underline" viewBox="0 0 400 18" preserveAspectRatio="none" aria-hidden="true">
            <path d="M 4 12 Q 95 3, 205 10 T 396 8" />
          </svg>
        </span>
      </h1>
      <p class="hero-desc">
        Uniting pseudonymized HRMS workload signals, validated PSS-10 screening, 30-second cognitive fatigue games,
        and Explainable AI (SHAP) so commanders balance unit strain and welfare officers intervene before crisis—without breaking trust.
      </p>
      <div class="cta-row">
        <a href="#bentoSection" class="cta-primary" onclick="document.getElementById('bentoSection').scrollIntoView({{behavior:'smooth'}}); return false;">
          Explore 4 Core Modules <span class="cta-arrow">→</span>
        </a>
        <div class="palette-pill-row" title="Golden Ratio Sovereign Olive Palette">
          <span class="swatch" style="background:#3EA36B;"></span> Main #3EA36B
          <span class="swatch" style="background:#F2735B;"></span> -137.5° #F2735B
          <span class="swatch" style="background:#E6B84C;"></span> Brass #E6B84C
          <span class="swatch" style="background:#9ECFA9;"></span> Light #9ECFA9
          <span class="swatch" style="background:#183E29;"></span> Dark #183E29
        </div>
      </div>
    </div>
  </section>

  <div class="bento-head" id="bentoSection">
    <h2>Mission-Critical Architecture (4-Card Bento)</h2>
    <span>Scroll-triggered GPU-composited reveal • Zero layout shift</span>
  </div>
  <div class="bento-grid">
    <article class="bento-card" data-idx="0">
      <span class="bento-tag">Module 01 • Anti-Stigma</span>
      <h3>🔒 SHA-256 Pseudonymized PSS-10</h3>
      <p>Clinically validated Cohen et al. (1983) 10-item screening with instant one-way cryptographic hashing. Anonymous reporting boosts disclosure nearly 3×.</p>
    </article>
    <article class="bento-card" data-idx="1">
      <span class="bento-tag gold">Module 02 • Objective Biomarker</span>
      <h3>🎮 Cognitive Stress Game Zone</h3>
      <p>30-second Tactical Reflex (PVT) and Stroop Focus games measure reaction-time drift and cognitive load that bypasses survey underreporting, paired with 4-4-4-4 Box Breathing.</p>
    </article>
    <article class="bento-card" data-idx="2">
      <span class="bento-tag">Module 03 • Explainable AI</span>
      <h3>🧠 XGBoost + SHAP Risk Triage</h3>
      <p>Eliminates black-box alert fatigue by surfacing exact positive risk drivers (duty hours, denied leaves, hard postings) and mapping each to non-punitive welfare actions.</p>
    </article>
    <article class="bento-card" data-idx="3">
      <span class="bento-tag gold">Module 04 • Decision Support</span>
      <h3>🎛️ Commander What-If Simulator</h3>
      <p>Strictly aggregated company analytics protect individual privacy while letting Commanders simulate duty-hour cuts and leave clearances live on the ML engine.</p>
    </article>
  </div>

  <script>
    // --- 1. Interactive Kinetic Hero Canvas (36 dots/lines, 6s sine drift, 32px cursor repel within 140px over 0.35s) ---
    (function() {{
      const hero = document.getElementById('heroShell');
      const canvas = document.getElementById('kineticCanvas');
      const ctx = canvas.getContext('2d');
      const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      const isTouch = window.matchMedia('(pointer: coarse)').matches;
      const NUM_DOTS = 36;
      const REPEL_RADIUS = 140;
      const MAX_REPEL = 32;
      let width = 0, height = 0, dpr = Math.min(window.devicePixelRatio || 1, 2);
      const pointer = {{ x: -9999, y: -9999, active: false }};
      const dots = [];

      function initDots() {{
        dots.length = 0;
        for (let i = 0; i < NUM_DOTS; i++) {{
          const bx = (0.08 + ((i * 37) % 88) / 100) * width;
          const by = (0.10 + ((i * 53) % 82) / 100) * height;
          dots.push({{
            bx, by, x: bx, y: by,
            ox: 0, oy: 0,
            phaseX: (i * 0.7) % (Math.PI * 2),
            phaseY: (i * 1.1) % (Math.PI * 2),
            amp: 5 + (i % 4) * 2.2,
            r: i % 5 === 0 ? 3.2 : 2.2,
            gold: i % 6 === 0
          }});
        }}
      }}

      function resize() {{
        const rect = hero.getBoundingClientRect();
        width = rect.width; height = rect.height;
        canvas.width = width * dpr; canvas.height = height * dpr;
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        initDots();
      }}
      resize();
      window.addEventListener('resize', resize);

      if (!isTouch && !reducedMotion) {{
        hero.addEventListener('pointermove', (e) => {{
          const rect = hero.getBoundingClientRect();
          pointer.x = e.clientX - rect.left;
          pointer.y = e.clientY - rect.top;
          pointer.active = true;
        }});
        hero.addEventListener('pointerleave', () => {{ pointer.active = false; }});
      }}

      let lastTime = performance.now();
      function draw(now) {{
        const dtSec = Math.min(0.05, (now - lastTime) / 1000);
        lastTime = now;
        const lerpAlpha = 1 - Math.exp(-dtSec / 0.11); // ~0.35s smooth settling
        ctx.clearRect(0, 0, width, height);

        const omega = (Math.PI * 2) / 6000; // 6-second sine loop
        for (const d of dots) {{
          const driftX = (reducedMotion || isTouch) ? 0 : Math.sin(now * omega + d.phaseX) * d.amp;
          const driftY = (reducedMotion || isTouch) ? 0 : Math.cos(now * omega + d.phaseY) * d.amp;
          const baseX = d.bx + driftX;
          const baseY = d.by + driftY;

          let targetOx = 0, targetOy = 0;
          if (pointer.active && !reducedMotion && !isTouch) {{
            const dx = baseX - pointer.x;
            const dy = baseY - pointer.y;
            const dist = Math.hypot(dx, dy);
            if (dist < REPEL_RADIUS && dist > 0.001) {{
              const force = (1 - dist / REPEL_RADIUS) * MAX_REPEL;
              targetOx = (dx / dist) * force;
              targetOy = (dy / dist) * force;
            }}
          }}
          d.ox += (targetOx - d.ox) * lerpAlpha;
          d.oy += (targetOy - d.oy) * lerpAlpha;
          d.x = baseX + d.ox;
          d.y = baseY + d.oy;
        }}

        // Subtle connecting tactical lines
        ctx.lineWidth = 1;
        for (let i = 0; i < dots.length; i++) {{
          for (let j = i + 1; j < dots.length; j++) {{
            const dist = Math.hypot(dots[i].x - dots[j].x, dots[i].y - dots[j].y);
            if (dist < 115) {{
              const a = (1 - dist / 115) * 0.18;
              ctx.strokeStyle = `rgba(62, 163, 107, ${{(a * 2.1).toFixed(3)}})`;
              ctx.beginPath();
              ctx.moveTo(dots[i].x, dots[i].y);
              ctx.lineTo(dots[j].x, dots[j].y);
              ctx.stroke();
            }}
          }}
        }}

        // Geometric dots
        for (const d of dots) {{
          ctx.fillStyle = d.gold ? 'rgba(230, 184, 76, 0.92)' : 'rgba(62, 163, 107, 0.85)';
          ctx.beginPath();
          ctx.arc(d.x, d.y, d.r, 0, Math.PI * 2);
          ctx.fill();
        }}

        if (!reducedMotion && !isTouch) {{
          requestAnimationFrame(draw);
        }}
      }}
      requestAnimationFrame(draw);
    }})();

    // --- 2. Scroll-Triggered Bento Reveal (80% viewport entry, animate once) ---
    (function() {{
      const cards = document.querySelectorAll('.bento-card');
      if (!('IntersectionObserver' in window)) {{
        cards.forEach(c => c.classList.add('revealed'));
        return;
      }}
      const obs = new IntersectionObserver((entries, observer) => {{
        entries.forEach(entry => {{
          if (entry.isIntersecting) {{
            entry.target.classList.add('revealed');
            observer.unobserve(entry.target);
          }}
        }});
      }}, {{ rootMargin: '0px 0px -20% 0px', threshold: 0.05 }});
      cards.forEach(c => obs.observe(c));
    }})();

    // --- 3. 3D Magnetic Tilt + Golden Cursor Spotlight on Bento Cards ---
    (function() {{
      if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || window.matchMedia('(pointer: coarse)').matches) return;
      document.querySelectorAll('.bento-card').forEach(card => {{
        card.addEventListener('pointermove', (e) => {{
          const r = card.getBoundingClientRect();
          const x = e.clientX - r.left;
          const y = e.clientY - r.top;
          const rx = ((y / r.height) - 0.5) * -7;
          const ry = ((x / r.width) - 0.5) * 7;
          card.style.transform = `perspective(700px) rotateX(${{rx.toFixed(2)}}deg) rotateY(${{ry.toFixed(2)}}deg) translateY(-4px)`;
          card.style.backgroundImage = `radial-gradient(circle 220px at ${{x}}px ${{y}}px, rgba(230,184,76,0.16), transparent 70%), var(--card-bg)`;
        }});
        card.addEventListener('pointerleave', () => {{
          card.style.transform = 'translateY(0)';
          card.style.backgroundImage = 'var(--card-bg)';
        }});
      }});
    }})();

  </script>
</body>
</html>"""

    try:
        st.iframe(hero_bento_html, height=960)
    except Exception:
        components.html(hero_bento_html, height=960, scrolling=False)

    st.markdown("---")
    render_html("<h3 style=' margin-bottom:0.6rem;'>⚡ Jump Directly Into Live Demo Modules</h3>")
    q1, q2, q3, q4 = st.columns(4)
    with q1:
        st.button(
            "👤 Jawan Check-In →",
            type="primary",
            width="stretch",
            key="jump_jawan",
            on_click=navigate_to,
            args=("Personnel (Jawan) — Mobile Self-Check-In",),
        )
    with q2:
        st.button(
            "🎮 Cognitive Game Zone →",
            width="stretch",
            key="jump_game",
            on_click=navigate_to,
            args=("Cognitive Game Zone — Gamified Stress Check",),
        )
    with q3:
        st.button(
            "📊 Commander Simulator →",
            width="stretch",
            key="jump_cmd",
            on_click=navigate_to,
            args=("Commander — Unit Readiness & What-If Simulator",),
        )
    with q4:
        st.button(
            "👥 Welfare Triage & SHAP →",
            width="stretch",
            key="jump_welfare",
            on_click=navigate_to,
            args=("Welfare Officer — Pseudonymized Triage & Alerts",),
        )

# ============================================================================
# View 1: Personnel (Jawan) — Mobile Self-Check-In
# ============================================================================
elif "Personnel" in role:
    render_html("<h1 style='margin:0; '>👤 Personnel Self-Check-In</h1>")
    render_html("<p style='color:#94A3B8; margin-top:0.25rem;'>Private, voluntary PSS-10 wellness screening for CAPF personnel</p>")

    col1, col2, col3 = st.columns([1, 2.2, 1])
    with col2:
        render_html(
            """
            <div class='mobile-shell'>
                <div style='display:flex; justify-content:space-between; align-items:center;'>
                    <span style='color:#38BDF8; font-weight:700; font-size:0.95rem;'>📱 SAHAYAK MOBILE CHECK-IN</span>
                    <span style='background:rgba(16,185,129,0.16); color:#34D399; padding:3px 10px; border-radius:99px; font-size:0.7rem; font-weight:700;'>🔒 SHA-256 MASKED</span>
                </div>
            </div>
            """
        )

        st.subheader("Step 1: Service Identification")
        service_num = st.text_input(
            "Service Number (e.g., CAPF-2024-0101)",
            placeholder="Enter your service number",
            key="service_num",
        )

        pseudo_id = None
        if service_num:
            pseudo_id = pseudonymize_id(service_num)
            render_html(
                f"""
                <div class='privacy-banner'>
                    <strong>✓ Identity hashed before storage.</strong><br>
                    Pseudonymous Token: <code style='font-size:1.05rem; font-weight:700; color:#38BDF8;'>{pseudo_id}</code><br>
                    Your Commander <em>never</em> sees your individual answers.
                </div>
                """
            )

        st.subheader("Step 2: Assignment & Rest")
        c_a, c_b = st.columns(2)
        with c_a:
            company = st.selectbox("Company", ["Alpha Coy", "Bravo Coy", "Charlie Coy", "Delta Coy"], key="company")
        with c_b:
            sleep_hrs = st.slider("Avg Sleep (hrs/night)", 3.5, 9.0, 6.5, 0.5, key="sleep_hrs")

        st.subheader("Step 3: Perceived Stress Scale (PSS-10)")
        st.caption("Rate how often you felt this way over the last month (0 = Never, 4 = Very Often)")

        responses = []
        for q in PSS10_QUESTIONS:
            col_a, col_b = st.columns([3, 1.4])
            with col_a:
                render_html(f"<div style='padding-top:0.35rem; font-size:0.88rem; '>{q['id']}. {q['text']}</div>")
            with col_b:
                resp = st.select_slider(
                    f"Q{q['id']}",
                    options=[opt[0] for opt in SCALE_OPTIONS],
                    value=2,
                    key=f"pss_{q['id']}",
                    label_visibility="collapsed",
                )
                responses.append(resp)

        requested_counselor = st.checkbox(
            "I would like a confidential callback from a Welfare Counselor",
            help="Logged strictly under your pseudonymous token.",
        )

        if st.button("🔒 Submit Anonymous Self-Check-In", type="primary", width="stretch"):
            if not service_num:
                st.error("Please enter your service number first.")
            else:
                try:
                    pss_result = score_pss10(responses)
                    existing = get_personnel_by_pseudo_id(pseudo_id)
                    if existing:
                        row = pd.Series(existing)
                        row["sleep_hours_avg"] = sleep_hrs
                    else:
                        row = pd.Series(
                            {
                                "pseudo_id": pseudo_id,
                                "company": company,
                                "posting_zone": "Semi-Field",
                                "weekly_duty_hours": 52.0,
                                "days_since_last_leave": 65,
                                "leave_requests_denied": 1,
                                "hard_posting_months": 6,
                                "night_shift_ratio": 0.3,
                                "transfers_3yr": 1,
                                "family_separation_months": 4,
                                "sleep_hours_avg": sleep_hrs,
                                "pss10_score": pss_result["total_score"],
                            }
                        )

                    row["pss10_score"] = pss_result["total_score"]
                    risk_score, risk_tier = predict_risk(row)
                    drivers = get_shap_drivers(row)
                    top_driver = drivers[0]["feature_name"] if drivers else "PSS-10 Stress Score"

                    update_personnel_assessment(
                        pseudo_id,
                        pss_result["total_score"],
                        risk_score,
                        risk_tier,
                        top_driver,
                        sleep_hours_avg=sleep_hrs,
                        company=company,
                    )
                    log_self_assessment(
                        pseudo_id,
                        company,
                        pss_result["total_score"],
                        pss_result["category"],
                        requested_counselor,
                    )

                    stress_pct = min(100, (pss_result["total_score"] / 40) * 100)
                    risk_class = "risk-low" if risk_tier == "Low" else ("risk-moderate" if risk_tier == "Moderate" else "risk-high")

                    render_html(
                        f"""
                        <div class='tactical-card stagger-1'>
                            <div style='display:flex; justify-content:space-between; margin-bottom:0.5rem;'>
                                <span style='color:#94A3B8; font-size:0.88rem;'>PSS-10 Stress Meter</span>
                                <span style=' font-weight:700;'>{pss_result['total_score']} / 40 ({pss_result['category']})</span>
                            </div>
                            <div style='background:#1E293B; border-radius:10px; height:12px; overflow:hidden; margin-bottom:0.8rem;'>
                                <div class='stress-bar-fill' style='width:{stress_pct}%;'></div>
                            </div>
                            <div style='display:flex; justify-content:space-between; align-items:center;'>
                                <span style=' font-size:0.9rem;'>Composite Risk Index: <strong>{risk_score}/100</strong></span>
                                <span class='risk-pill {risk_class}'>{risk_tier} RISK</span>
                            </div>
                        </div>
                        """
                    )

                    priority_cls = "priority-preventive" if risk_tier == "Low" else ("priority-recommended" if risk_tier == "Moderate" else "priority-urgent")
                    render_html(
                        f"""
                        <div class='recommendation-card {priority_cls} stagger-2'>
                            <strong style=''>Private Self-Care Guidance</strong>
                            <p style='margin:0.45rem 0 0 0;  font-size:0.9rem;'>{pss_result['self_care_message']}</p>
                        </div>
                        """
                    )
                    st.success("Check-in saved anonymously. Welfare Officer queue updated in real time.")
                except Exception as e:
                    st.error(f"Error processing submission: {e}")


# ============================================================================
# View 2: Cognitive Game Zone — Gamified Objective Stress Check
# ============================================================================
elif "Game Zone" in role:
    render_html("<h1 style='margin:0; '>🎮 Cognitive Game Zone — Objective Fatigue &amp; Stress Check</h1>")
    render_html(
        "<div class='privacy-banner'><strong>Why Games?</strong> Personnel often underreport stress on surveys due to stigma. "
        "30-second cognitive tests (Psychomotor Vigilance &amp; Stroop Interference) capture <strong>objective reaction-time drift and cognitive load</strong> that cannot be faked.</div>"
    )

    game_html = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }
  body { margin: 0; background: transparent; color: __G_TEXT__; }
  .arena {
    background: __G_ARENA_BG__;
    border: 1px solid __G_BORDER__;
    border-radius: 16px;
    padding: 20px;
    box-shadow: 0 12px 32px rgba(0,0,0,0.16);
  }
  .tabs { display: flex; gap: 10px; margin-bottom: 18px; flex-wrap: wrap; }
  .tab-btn {
    flex: 1; min-width: 160px; padding: 11px 14px; border-radius: 10px;
    border: 1px solid __G_BORDER__; background: __G_BOX_BG__; color: __G_MUTED__;
    font-weight: 700; font-size: 13px; cursor: pointer; transition: all 0.2s ease;
  }
  .tab-btn.active {
    background: rgba(56,189,248,0.16); color: #38BDF8;
    border-color: #38BDF8; box-shadow: 0 0 16px rgba(56,189,248,0.2);
  }
  .panel { display: none; }
  .panel.active { display: block; }
  .radar-wrap { display: flex; flex-direction: column; align-items: center; gap: 16px; padding: 10px 0; }
  .radar-btn {
    width: 210px; height: 210px; border-radius: 50%;
    border: 3px solid #334155; background: radial-gradient(circle, #1E293B, #0F172A);
    color: #E2E8F0; font-size: 18px; font-weight: 800; cursor: pointer;
    transition: transform 0.12s ease, box-shadow 0.2s ease, background 0.15s ease;
    user-select: none; letter-spacing: 0.04em;
  }
  .radar-btn:active { transform: scale(0.96); }
  .radar-wait { border-color: #F59E0B; background: radial-gradient(circle, rgba(245,158,11,0.22), #0F172A); color: #FCD34D; }
  .radar-go {
    border-color: #10B981; background: radial-gradient(circle, #10B981, #047857);
    color: #022C22; box-shadow: 0 0 40px rgba(16,185,129,0.65);
  }
  .radar-err { border-color: #EF4444; background: radial-gradient(circle, rgba(239,68,68,0.35), #0F172A); color: #FCA5A5; }
  .stats-row { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; width: 100%; max-width: 560px; }
  .stat-box {
    background: __G_BOX_BG__; border: 1px solid __G_BORDER__;
    border-radius: 12px; padding: 12px; text-align: center;
  }
  .stat-lbl { font-size: 11px; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.05em; }
  .stat-val { font-size: 22px; font-weight: 800; color: #38BDF8; margin-top: 4px; }
  .verdict-box {
    width: 100%; max-width: 560px; padding: 14px 16px; border-radius: 12px;
    background: rgba(56,189,248,0.08); border: 1px solid rgba(56,189,248,0.25);
    text-align: center; font-size: 14px; display: none;
  }
  .stroop-word {
    font-size: 52px; font-weight: 900; letter-spacing: 0.08em;
    margin: 14px 0; text-align: center; min-height: 64px;
  }
  .color-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; max-width: 520px; margin: 0 auto; }
  .c-btn {
    padding: 14px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.18);
    font-weight: 800; font-size: 14px; cursor: pointer; color: #FFF; transition: transform 0.1s;
  }
  .c-btn:active { transform: scale(0.95); }
  .primary-btn {
    padding: 10px 22px; border-radius: 10px; border: none; background: #38BDF8;
    color: #082F49; font-weight: 800; font-size: 14px; cursor: pointer; margin-top: 8px;
  }
  .breath-wrap { display: flex; flex-direction: column; align-items: center; gap: 18px; padding: 16px 0; }
  .breath-ring {
    width: 175px; height: 175px; border-radius: 50%;
    border: 4px solid #38BDF8; background: radial-gradient(circle, rgba(56,189,248,0.22), rgba(15,23,42,0.9));
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    box-shadow: 0 0 30px rgba(56,189,248,0.25);
    transition: transform 4s ease-in-out, box-shadow 4s ease-in-out, border-color 0.6s ease;
  }
  .breath-expand { transform: scale(1.24); box-shadow: 0 0 55px rgba(16,185,129,0.55); border-color: #10B981; }
  .breath-shrink { transform: scale(0.86); box-shadow: 0 0 18px rgba(56,189,248,0.2); border-color: #38BDF8; }
</style>
</head>
<body>
  <div class="arena">
    <div class="tabs">
      <button class="tab-btn active" onclick="switchTab('pvt', this)">⚡ 1. Tactical Reflex (PVT)</button>
      <button class="tab-btn" onclick="switchTab('stroop', this)">🎯 2. Stroop Focus Test</button>
      <button class="tab-btn" onclick="switchTab('breath', this)">🫁 3. 4-4-4-4 Box Breathing</button>
    </div>

    <div id="pvt" class="panel active">
      <div class="radar-wrap">
        <div style="color:#94A3B8; font-size:13px;">Click the radar when it flashes <strong style="color:#34D399;">GREEN</strong> (5 quick rounds). Measures sleep &amp; cognitive fatigue.</div>
        <button id="radarBtn" class="radar-btn" onclick="handleRadarClick()">START<br>REFLEX TEST</button>
        <div class="stats-row">
          <div class="stat-box"><div class="stat-lbl">Round</div><div class="stat-val" id="pvtRound">0 / 5</div></div>
          <div class="stat-box"><div class="stat-lbl">Avg Reaction</div><div class="stat-val" id="pvtAvg">-- ms</div></div>
          <div class="stat-box"><div class="stat-lbl">Fatigue Index</div><div class="stat-val" id="pvtFatigue">-- / 100</div></div>
        </div>
        <div id="pvtVerdict" class="verdict-box"></div>
      </div>
    </div>

    <div id="stroop" class="panel">
      <div class="radar-wrap">
        <div style="color:#94A3B8; font-size:13px;">Click the <strong style="color:#38BDF8;">INK COLOR</strong> (ignore what the word says!). 20-second cognitive load test.</div>
        <div id="stroopWord" class="stroop-word" style="color:#38BDF8;">READY?</div>
        <div class="color-grid">
          <button class="c-btn" style="background:#EF4444;" onclick="answerStroop('RED')">RED</button>
          <button class="c-btn" style="background:#3B82F6;" onclick="answerStroop('BLUE')">BLUE</button>
          <button class="c-btn" style="background:#10B981;" onclick="answerStroop('GREEN')">GREEN</button>
          <button class="c-btn" style="background:#F59E0B;" onclick="answerStroop('AMBER')">AMBER</button>
        </div>
        <button id="stroopStartBtn" class="primary-btn" onclick="startStroop()">START 20s CHALLENGE</button>
        <div class="stats-row" style="margin-top:8px;">
          <div class="stat-box"><div class="stat-lbl">Time Left</div><div class="stat-val" id="stroopTime">20s</div></div>
          <div class="stat-box"><div class="stat-lbl">Accuracy</div><div class="stat-val" id="stroopAcc">-- %</div></div>
          <div class="stat-box"><div class="stat-lbl">Stress Load</div><div class="stat-val" id="stroopLoad">-- / 100</div></div>
        </div>
        <div id="stroopVerdict" class="verdict-box"></div>
      </div>
    </div>

    <div id="breath" class="panel">
      <div class="breath-wrap">
        <div style="color:#94A3B8; font-size:13px;">Tactical 4-4-4-4 decompression protocol used by high-stress forces to lower cortisol in 60 seconds.</div>
        <div id="breathRing" class="breath-ring">
          <div id="breathPhase" style="font-size:18px; font-weight:800; ">READY</div>
          <div id="breathCount" style="font-size:32px; font-weight:900; color:#38BDF8; margin-top:4px;">4</div>
        </div>
        <button id="breathBtn" class="primary-btn" onclick="toggleBreath()">START DECOMPRESSION</button>
      </div>
    </div>
  </div>

  <script>
    function switchTab(id, btn) {
      document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      document.getElementById(id).classList.add('active');
      btn.classList.add('active');
    }
    let pvtState = 'idle', pvtTimer = null, pvtStart = 0, pvtTimes = [], pvtFalseStarts = 0;
    const radarBtn = document.getElementById('radarBtn');
    function nextPvtRound() {
      pvtState = 'waiting';
      radarBtn.className = 'radar-btn radar-wait';
      radarBtn.innerHTML = 'WAIT FOR<br>GREEN...';
      pvtTimer = setTimeout(() => {
        pvtState = 'ready';
        pvtStart = performance.now();
        radarBtn.className = 'radar-btn radar-go';
        radarBtn.innerHTML = 'ENGAGE<br>NOW!';
      }, 1400 + Math.random() * 2200);
    }
    function handleRadarClick() {
      if (pvtState === 'idle' || pvtState === 'done') {
        pvtTimes = []; pvtFalseStarts = 0;
        document.getElementById('pvtVerdict').style.display = 'none';
        document.getElementById('pvtRound').innerText = '0 / 5';
        document.getElementById('pvtAvg').innerText = '-- ms';
        document.getElementById('pvtFatigue').innerText = '-- / 100';
        nextPvtRound();
      } else if (pvtState === 'waiting') {
        clearTimeout(pvtTimer); pvtFalseStarts++;
        radarBtn.className = 'radar-btn radar-err';
        radarBtn.innerHTML = 'TOO EARLY!<br>RETRYING...';
        pvtState = 'cooldown';
        setTimeout(nextPvtRound, 900);
      } else if (pvtState === 'ready') {
        const rt = Math.round(performance.now() - pvtStart);
        pvtTimes.push(rt);
        const avg = Math.round(pvtTimes.reduce((a,b)=>a+b,0) / pvtTimes.length);
        document.getElementById('pvtRound').innerText = pvtTimes.length + ' / 5';
        document.getElementById('pvtAvg').innerText = avg + ' ms';
        if (pvtTimes.length < 5) {
          radarBtn.className = 'radar-btn';
          radarBtn.innerHTML = rt + ' ms<br><small>NEXT...</small>';
          pvtState = 'cooldown';
          setTimeout(nextPvtRound, 700);
        } else {
          pvtState = 'done';
          const lapses = pvtTimes.filter(t => t > 480).length;
          const fatigue = Math.min(100, Math.max(8, Math.round(((avg - 210) / 3.2) + lapses * 14 + pvtFalseStarts * 8)));
          document.getElementById('pvtFatigue').innerText = fatigue + ' / 100';
          radarBtn.className = 'radar-btn';
          radarBtn.innerHTML = 'DONE!<br><small>PLAY AGAIN</small>';
          const v = document.getElementById('pvtVerdict');
          v.style.display = 'block';
          let status = fatigue < 35 ? '🟢 SHARP & ALERT' : (fatigue < 65 ? '🟡 MILD COGNITIVE FATIGUE' : '🔴 HIGH COGNITIVE STRAIN — REST RECOMMENDED');
          v.innerHTML = `<strong>${status}</strong><br><span style="color:#94A3B8;">Avg RT: ${avg}ms | Lapses (>480ms): ${lapses} | Impulsive False Starts: ${pvtFalseStarts}</span>`;
        }
      }
    }
    const COLORS = [
      { name: 'RED', hex: '#EF4444' }, { name: 'BLUE', hex: '#3B82F6' },
      { name: 'GREEN', hex: '#10B981' }, { name: 'AMBER', hex: '#F59E0B' }
    ];
    let stroopActive = false, stroopCorrect = 0, stroopTotal = 0, stroopAnswer = '', stroopClock = null, stroopSecs = 20;
    function nextStroop() {
      const word = COLORS[Math.floor(Math.random() * 4)];
      let ink = COLORS[Math.floor(Math.random() * 4)];
      if (Math.random() < 0.75) { while (ink.name === word.name) ink = COLORS[Math.floor(Math.random() * 4)]; }
      stroopAnswer = ink.name;
      const el = document.getElementById('stroopWord');
      el.innerText = word.name; el.style.color = ink.hex;
    }
    function startStroop() {
      stroopActive = true; stroopCorrect = 0; stroopTotal = 0; stroopSecs = 20;
      document.getElementById('stroopVerdict').style.display = 'none';
      document.getElementById('stroopTime').innerText = '20s';
      document.getElementById('stroopAcc').innerText = '-- %';
      document.getElementById('stroopLoad').innerText = '-- / 100';
      nextStroop();
      clearInterval(stroopClock);
      stroopClock = setInterval(() => {
        stroopSecs--;
        document.getElementById('stroopTime').innerText = stroopSecs + 's';
        if (stroopSecs <= 0) {
          clearInterval(stroopClock); stroopActive = false;
          const acc = stroopTotal ? Math.round((stroopCorrect / stroopTotal) * 100) : 0;
          const load = Math.min(100, Math.max(10, Math.round((100 - acc) * 1.1 + Math.max(0, 14 - stroopTotal) * 3)));
          document.getElementById('stroopAcc').innerText = acc + '%';
          document.getElementById('stroopLoad').innerText = load + ' / 100';
          const v = document.getElementById('stroopVerdict');
          v.style.display = 'block';
          const tag = load < 35 ? '🟢 HIGH EXECUTIVE FOCUS' : (load < 65 ? '🟡 MODERATE COGNITIVE LOAD' : '🔴 ELEVATED INTERFERENCE / STRESS');
          v.innerHTML = `<strong>${tag}</strong><br><span style="color:#94A3B8;">Answered: ${stroopTotal} | Correct: ${stroopCorrect} (${acc}%)</span>`;
        }
      }, 1000);
    }
    function answerStroop(choice) {
      if (!stroopActive) return;
      stroopTotal++;
      if (choice === stroopAnswer) stroopCorrect++;
      document.getElementById('stroopAcc').innerText = Math.round((stroopCorrect / stroopTotal) * 100) + '%';
      nextStroop();
    }
    let breathRunning = false, breathTimer = null, stepIdx = 0, secLeft = 4;
    const PHASES = [
      { label: 'INHALE', cls: 'breath-expand' }, { label: 'HOLD', cls: 'breath-expand' },
      { label: 'EXHALE', cls: 'breath-shrink' }, { label: 'HOLD', cls: 'breath-shrink' }
    ];
    function toggleBreath() {
      const btn = document.getElementById('breathBtn');
      const ring = document.getElementById('breathRing');
      if (breathRunning) {
        clearInterval(breathTimer); breathRunning = false;
        btn.innerText = 'START DECOMPRESSION';
        ring.className = 'breath-ring';
        document.getElementById('breathPhase').innerText = 'READY';
        document.getElementById('breathCount').innerText = '4';
        return;
      }
      breathRunning = true; stepIdx = 0; secLeft = 4;
      btn.innerText = 'STOP';
      applyBreathPhase();
      breathTimer = setInterval(() => {
        secLeft--;
        if (secLeft <= 0) { stepIdx = (stepIdx + 1) % 4; secLeft = 4; applyBreathPhase(); }
        document.getElementById('breathCount').innerText = secLeft;
      }, 1000);
    }
    function applyBreathPhase() {
      const p = PHASES[stepIdx];
      document.getElementById('breathPhase').innerText = p.label;
      document.getElementById('breathRing').className = 'breath-ring ' + p.cls;
    }
  </script>
</body>
</html>"""

    game_html = (
        game_html
        .replace("__G_TEXT__", "#0F172A" if is_light else "#E2E8F0")
        .replace("__G_ARENA_BG__", "linear-gradient(145deg, #FFFFFF, #F1F5F9)" if is_light else "linear-gradient(145deg, #0F172A, #0B1120)")
        .replace("__G_BOX_BG__", "#FFFFFF" if is_light else "#111827")
        .replace("__G_BORDER__", "rgba(26,78,80,0.22)" if is_light else "rgba(56,189,248,0.28)")
        .replace("__G_MUTED__", "#475569" if is_light else "#94A3B8")
    )
    try:
        st.iframe(game_html, height=520)
    except Exception:
        components.html(game_html, height=520, scrolling=False)

    st.markdown("---")
    render_html("<h3 style=''>🔗 Fuse Cognitive Score with Pseudonymous Welfare Profile</h3>")
    gc1, gc2, gc3 = st.columns(3)
    with gc1:
        g_service = st.text_input("Service Number (Hashed Instantly)", value="CAPF-2024-0101", key="g_svc")
    with gc2:
        g_rt = st.slider("Your PVT Avg Reaction Time (ms)", 180, 650, 310, 10)
    with gc3:
        g_fatigue = st.slider("Your Cognitive Fatigue / Load Index", 0, 100, 38, 1)

    if st.button("Compute Objective + Self-Report Alignment", type="primary"):
        tok = pseudonymize_id(g_service)
        rec = get_personnel_by_pseudo_id(tok)
        pss_val = rec["pss10_score"] if (rec and rec.get("pss10_score") is not None) else 18
        norm_pss = round((pss_val / 40.0) * 100, 1)
        gap = abs(g_fatigue - norm_pss)

        c_r1, c_r2, c_r3 = st.columns(3)
        with c_r1:
            render_kpi_card("Pseudonymous Token", tok, "SHA-256 Protected", "#38BDF8")
        with c_r2:
            render_kpi_card("Cognitive Fatigue", f"{g_fatigue}/100", f"Avg RT: {g_rt} ms", "#F59E0B" if g_fatigue >= 45 else "#10B981")
        with c_r3:
            flag = "Underreporting Alert" if (g_fatigue - norm_pss) > 20 else "Aligned"
            render_kpi_card("Survey vs. Game Gap", f"{gap:.0f} pts", flag, "#EF4444" if flag != "Aligned" else "#10B981")

        if (g_fatigue - norm_pss) > 20:
            st.warning(
                "Objective cognitive fatigue is significantly higher than self-reported PSS-10. "
                "This flags potential **stigma-driven underreporting** for gentle, confidential welfare outreach."
            )
        else:
            st.success("Objective cognitive performance aligns cleanly with self-reported wellness.")


# ============================================================================
# View 3: Commander — Unit Readiness & Predictive What-If Simulator
# ============================================================================
elif "Commander" in role:
    render_html("<h1 style='margin:0; '>📊 Commander — Unit Readiness Dashboard</h1>")
    render_html(
        "<div class='privacy-banner'><strong>Strict RBAC Enforced:</strong> Individual identities, tokens, and PSS-10 responses are "
        "<strong>cryptographically hidden</strong> from Command. Showing aggregated company-level trends only for proactive workload balancing.</div>"
    )

    df = get_all_personnel()

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        render_kpi_card("Personnel", len(df), "Monitored Across 4 Coys", "#38BDF8", class_name="stagger-1")
    with col2:
        low_moderate = len(df[df["risk_tier"].isin(["Low", "Moderate"])])
        render_kpi_card("Force Readiness", f"{(low_moderate/max(len(df),1)*100):.0f}%", "Low/Moderate Risk", "#10B981", class_name="stagger-2")
    with col3:
        high_df = df[df["risk_tier"] == "High"]
        high_coy = high_df["company"].value_counts().idxmax() if len(high_df) > 0 else "None"
        render_kpi_card("Highest Strain", high_coy, f"{len(high_df)} High-Risk Forcewide", "#EF4444", class_name="stagger-3")
    with col4:
        avg_duty = df["weekly_duty_hours"].mean()
        render_kpi_card("Avg Workload", f"{avg_duty:.1f} hrs", "Weekly Duty Hours", "#F59E0B", class_name="stagger-4")

    st.markdown("---")
    ch1, ch2 = st.columns(2)

    with ch1:
        render_html("<h3 style=' margin-top:0;'>📊 Company Stress Distribution</h3>")
        risk_counts = df.groupby(["company", "risk_tier"]).size().unstack(fill_value=0)
        for tier in ["Low", "Moderate", "High"]:
            if tier not in risk_counts.columns:
                risk_counts[tier] = 0
        risk_counts = risk_counts[["Low", "Moderate", "High"]]

        fig = go.Figure(
            data=[
                go.Bar(name="Low", x=risk_counts.index, y=risk_counts["Low"], marker_color="#10B981"),
                go.Bar(name="Moderate", x=risk_counts.index, y=risk_counts["Moderate"], marker_color="#F59E0B"),
                go.Bar(name="High", x=risk_counts.index, y=risk_counts["High"], marker_color="#EF4444"),
            ]
        )
        fig.update_layout(
            barmode="stack",
            height=360,
            yaxis_title="Personnel Count",
            paper_bgcolor=PLOTLY_PAPER_BG,
            plot_bgcolor=PLOTLY_PLOT_BG,
            font=dict(color=PLOTLY_FONT_COLOR),
            xaxis=dict(tickfont=dict(color=PLOTLY_TICK_COLOR), gridcolor=PLOTLY_GRID_COLOR),
            yaxis=dict(tickfont=dict(color=PLOTLY_TICK_COLOR), gridcolor=PLOTLY_GRID_COLOR),
        )
        st.plotly_chart(fig, width="stretch", theme=None)

    with ch2:
        render_html("<h3 style=' margin-top:0;'>🏔️ Risk by Posting Zone</h3>")
        zone_df = df.groupby("posting_zone").agg(
            avg_risk_score=("risk_score", "mean"),
            high_risk_count=("risk_tier", lambda x: (x == "High").sum()),
        ).reset_index()

        fig3 = go.Figure(
            data=[
                go.Bar(name="Avg Risk Score", x=zone_df["posting_zone"], y=zone_df["avg_risk_score"], marker_color="#F59E0B"),
                go.Bar(name="High-Risk Count", x=zone_df["posting_zone"], y=zone_df["high_risk_count"], marker_color="#EF4444"),
            ]
        )
        fig3.update_layout(
            barmode="group",
            height=360,
            paper_bgcolor=PLOTLY_PAPER_BG,
            plot_bgcolor=PLOTLY_PLOT_BG,
            font=dict(color=PLOTLY_FONT_COLOR),
            xaxis=dict(tickfont=dict(color=PLOTLY_TICK_COLOR), gridcolor=PLOTLY_GRID_COLOR),
            yaxis=dict(tickfont=dict(color=PLOTLY_TICK_COLOR), gridcolor=PLOTLY_GRID_COLOR),
        )
        st.plotly_chart(fig3, width="stretch", theme=None)

    render_html("<h3 style=' margin-top:0.5rem;'>📈 Operational Load vs. Leave Backlog</h3>")
    load_df = df.groupby("company").agg(
        weekly_duty_hours=("weekly_duty_hours", "mean"),
        days_since_last_leave=("days_since_last_leave", "mean"),
    ).reset_index()

    fig2 = go.Figure()
    fig2.add_hrect(y0=55, y1=80, line_width=0, fillcolor="rgba(239,68,68,0.10)", layer="below")
    fig2.add_trace(
        go.Scatter(
            x=load_df["days_since_last_leave"],
            y=load_df["weekly_duty_hours"],
            mode="markers+text",
            marker=dict(
                size=22,
                color=load_df["weekly_duty_hours"],
                colorscale="RdYlGn_r",
                showscale=True,
                colorbar=dict(title="Duty Hrs", tickfont=dict(color=PLOTLY_TICK_COLOR), thickness=12),
            ),
            text=load_df["company"],
            textposition="top center",
            textfont=dict(color=PLOTLY_FONT_COLOR, size=12),
        )
    )
    fig2.add_hline(y=55, line_dash="dash", line_color="#EF4444", annotation_text="Burnout Threshold (55 hrs/wk)")
    fig2.update_layout(
        height=360,
        paper_bgcolor=PLOTLY_PAPER_BG,
        plot_bgcolor=PLOTLY_PLOT_BG,
        font=dict(color=PLOTLY_FONT_COLOR),
        xaxis=dict(title="Avg Days Since Last Leave", tickfont=dict(color=PLOTLY_TICK_COLOR), gridcolor=PLOTLY_GRID_COLOR),
        yaxis=dict(title="Avg Weekly Duty Hours", tickfont=dict(color=PLOTLY_TICK_COLOR), gridcolor=PLOTLY_GRID_COLOR),
        showlegend=False,
    )
    st.plotly_chart(fig2, width="stretch", theme=None)

    highest_risk_coy = df.groupby("company")["risk_score"].mean().idxmax()
    coy_high_count = len(df[(df["company"] == highest_risk_coy) & (df["risk_tier"] == "High")])
    coy_avg_duty = df[df["company"] == highest_risk_coy]["weekly_duty_hours"].mean()
    render_unit_strain_advisory(highest_risk_coy, coy_high_count, coy_avg_duty)

    # --- PREDICTIVE WHAT-IF WORKLOAD SIMULATOR ---
    st.markdown("---")
    render_html("<h3 style='color:#38BDF8;'>🎛️ Predictive What-If Intervention Simulator</h3>")
    st.caption("Simulate macro-level roster & leave policy changes on live ML predictions before issuing unit orders.")

    coy_list = sorted(df["company"].unique().tolist())
    default_idx = coy_list.index("Charlie Coy") if "Charlie Coy" in coy_list else 0
    sim_coy = st.selectbox("Target Company for Policy Simulation", coy_list, index=default_idx)

    s1, s2, s3 = st.columns(3)
    with s1:
        duty_cut = st.slider("Reduce Weekly Duty Hours", 0, 15, 6, 1, format="-%d hrs")
    with s2:
        leave_cut = st.slider("Clear Leave Backlog", 0, 90, 35, 5, format="-%d days")
    with s3:
        sleep_gain = st.slider("Improve Avg Rest / Sleep", 0.0, 1.5, 0.5, 0.25, format="+%.2f hrs")

    coy_df = df[df["company"] == sim_coy].copy()
    baseline_scored = predict_batch(coy_df)

    sim_df = coy_df.copy()
    sim_df["weekly_duty_hours"] = (sim_df["weekly_duty_hours"] - duty_cut).clip(lower=38.0)
    sim_df["days_since_last_leave"] = (sim_df["days_since_last_leave"] - leave_cut).clip(lower=7)
    sim_df["sleep_hours_avg"] = (sim_df["sleep_hours_avg"] + sleep_gain).clip(upper=8.5)
    projected_scored = predict_batch(sim_df)

    base_high_cnt = int((baseline_scored["pred_risk_tier"] == "High").sum())
    proj_high_cnt = int((projected_scored["pred_risk_tier"] == "High").sum())
    base_high_pct = (base_high_cnt / max(len(coy_df), 1)) * 100
    proj_high_pct = (proj_high_cnt / max(len(coy_df), 1)) * 100
    rescued = max(0, base_high_cnt - proj_high_cnt)

    sk1, sk2, sk3 = st.columns(3)
    with sk1:
        render_kpi_card("Current High-Risk %", f"{base_high_pct:.1f}%", f"{base_high_cnt} personnel in {sim_coy}", "#EF4444")
    with sk2:
        render_kpi_card("Projected High-Risk %", f"{proj_high_pct:.1f}%", f"{proj_high_cnt} personnel after policy", "#10B981")
    with sk3:
        render_kpi_card(
            "Moved Out of High Risk",
            f"-{rescued} Personnel",
            f"Avg Risk Drop: {baseline_scored['pred_risk_score'].mean() - projected_scored['pred_risk_score'].mean():.1f} pts",
            "#38BDF8",
        )

    tiers = ["Low", "Moderate", "High"]
    base_counts = [int((baseline_scored["pred_risk_tier"] == t).sum()) for t in tiers]
    proj_counts = [int((projected_scored["pred_risk_tier"] == t).sum()) for t in tiers]

    fig_sim = go.Figure(
        data=[
            go.Bar(name="Current Baseline", x=tiers, y=base_counts, marker_color="#64748B"),
            go.Bar(name="Projected After Policy", x=tiers, y=proj_counts, marker_color="#38BDF8"),
        ]
    )
    fig_sim.update_layout(
        barmode="group",
        height=320,
        paper_bgcolor=PLOTLY_PAPER_BG,
        plot_bgcolor=PLOTLY_PLOT_BG,
        font=dict(color=PLOTLY_FONT_COLOR),
        yaxis_title="Personnel Count",
        xaxis=dict(color=PLOTLY_TICK_COLOR, tickfont=dict(color=PLOTLY_TICK_COLOR)),
        yaxis=dict(color=PLOTLY_TICK_COLOR, tickfont=dict(color=PLOTLY_TICK_COLOR), gridcolor=PLOTLY_GRID_COLOR),
        legend=dict(font=dict(color=PLOTLY_FONT_COLOR)),
    )
    st.plotly_chart(fig_sim, width="stretch", theme=None)


# ============================================================================
# View 4: Welfare Officer — Pseudonymized Triage & Alerts
# ============================================================================
elif "Welfare Officer" in role:
    render_html("<h1 style='margin:0; '>👥 Welfare Officer — Pseudonymized Triage</h1>")
    render_html(
        "<div class='privacy-banner'>Pseudonymized tokens + SHAP explanations + non-punitive intervention logging. Raw service numbers are never exposed.</div>"
    )

    df = get_all_personnel()

    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        risk_filter = st.selectbox("Risk Tier", ["All", "High", "Moderate", "Low"], key="risk_filter")
    with col_f2:
        company_filter = st.selectbox("Company", ["All"] + sorted(df["company"].unique().tolist()), key="company_filter")
    with col_f3:
        counselor_filter = st.selectbox("Counselor Callback", ["All", "Requested", "Not Requested"], key="counselor_filter")

    filtered_df = df.copy()
    if risk_filter != "All":
        filtered_df = filtered_df[filtered_df["risk_tier"] == risk_filter]
    if company_filter != "All":
        filtered_df = filtered_df[filtered_df["company"] == company_filter]

    counselor_requested_ids = get_counselor_requests()
    filtered_df["counselor_requested"] = filtered_df["pseudo_id"].apply(
        lambda x: "Yes" if x in counselor_requested_ids else "No"
    )
    if counselor_filter == "Requested":
        filtered_df = filtered_df[filtered_df["counselor_requested"] == "Yes"]
    elif counselor_filter == "Not Requested":
        filtered_df = filtered_df[filtered_df["counselor_requested"] == "No"]

    def get_latest_intervention_status(pid):
        logs = get_intervention_logs(pid)
        return logs.iloc[-1]["status"] if len(logs) > 0 else "No Action"

    filtered_df["intervention_status"] = filtered_df["pseudo_id"].apply(get_latest_intervention_status)
    filtered_df = filtered_df.sort_values("risk_score", ascending=False)

    st.subheader("🔔 Priority Alert Queue")

    def risk_style(val):
        if is_light:
            if val == "High":
                return "background-color: #FEE2E2; color: #991B1B; font-weight: 700;"
            if val == "Moderate":
                return "background-color: #FEF3C7; color: #92400E; font-weight: 700;"
            return "background-color: #D1FAE5; color: #065F46; font-weight: 700;"
        if val == "High":
            return "background-color: rgba(239,68,68,0.22); color: #FCA5A5; font-weight: 700;"
        if val == "Moderate":
            return "background-color: rgba(245,158,11,0.22); color: #FCD34D; font-weight: 700;"
        return "background-color: rgba(16,185,129,0.22); color: #6EE7B7; font-weight: 700;"

    display_cols = ["pseudo_id", "company", "posting_zone", "risk_score", "risk_tier", "top_driver", "counselor_requested", "intervention_status"]
    styled_df = filtered_df[display_cols].style.map(risk_style, subset=["risk_tier"])
    st.dataframe(styled_df, width="stretch", hide_index=True)

    render_html("<h3 style=' margin-top:1rem;'>🔍 Case Dossier Explorer</h3>")
    if len(filtered_df) > 0:
        selected_id = st.selectbox("Select Pseudonymous Token for Detailed Review", filtered_df["pseudo_id"].tolist(), key="case_selector")
        record = get_personnel_by_pseudo_id(selected_id)

        if record:
            risk_val = float(record.get("risk_score", 50))
            tier = record.get("risk_tier", "Low")
            gauge_color = "#EF4444" if tier == "High" else ("#F59E0B" if tier == "Moderate" else "#10B981")

            col_gauge, col_tiles = st.columns([1, 2])
            with col_gauge:
                fig_gauge = go.Figure(
                    go.Indicator(
                        mode="gauge+number",
                        value=risk_val,
                        title={"text": "STRESS RISK INDEX", "font": {"color": "#94A3B8", "size": 12}},
                        number={"font": {"color": gauge_color, "size": 34}},
                        gauge={
                            "axis": {"range": [0, 100], "tickcolor": "#64748B"},
                            "bar": {"color": gauge_color, "thickness": 0.28},
                            "bgcolor": "rgba(0,0,0,0)",
                            "steps": [
                                {"range": [0, 40], "color": "rgba(16,185,129,0.18)"},
                                {"range": [40, 70], "color": "rgba(245,158,11,0.18)"},
                                {"range": [70, 100], "color": "rgba(239,68,68,0.18)"},
                            ],
                        },
                    )
                )
                fig_gauge.update_layout(height=240, paper_bgcolor=PLOTLY_PAPER_BG, font=dict(color=PLOTLY_FONT_COLOR), margin=dict(t=40, b=10, l=20, r=20))
                st.plotly_chart(fig_gauge, width="stretch", theme=None)

            with col_tiles:
                metric_templates = [
                    ("📊", "Risk Tier", tier, gauge_color),
                    ("⏱️", "Weekly Duty", f"{record.get('weekly_duty_hours', 0):.0f} hrs", "#38BDF8"),
                    ("🏖️", "Days Since Leave", f"{record.get('days_since_last_leave', 0)} d", "#F59E0B"),
                    ("🚫", "Denied Leaves", f"{record.get('leave_requests_denied', 0)}", "#EF4444"),
                    ("🏔️", "Hard Posting", f"{record.get('hard_posting_months', 0)} mos", "#A78BFA"),
                    ("😴", "Avg Sleep", f"{record.get('sleep_hours_avg', 0):.1f} hrs", "#10B981"),
                ]
                tiles_html = "<div style='display:grid; grid-template-columns:repeat(3,1fr); gap:0.65rem; padding-top:0.5rem;'>"
                for icon, label, val, color in metric_templates:
                    tiles_html += (
                        "<div class='mini-tile'>"
                        f"<div style='font-size:1.2rem;'>{icon}</div>"
                        f"<div class='mini-tile-lbl'>{label}</div>"
                        f"<div style='font-weight:700; color:{color}; font-size:1.05rem;'>{val}</div></div>"
                    )
                tiles_html += "</div>"
                render_html(tiles_html)

            drivers = get_shap_drivers(pd.Series(record))
            drivers_top = drivers[:8][::-1]
            fig_shap = go.Figure(
                go.Bar(
                    x=[d["shap_value"] for d in drivers_top],
                    y=[d["feature_name"] for d in drivers_top],
                    orientation="h",
                    marker_color=["#EF4444" if d["shap_value"] > 0 else "#10B981" for d in drivers_top],
                    text=[f"{d['shap_value']:+.3f}" for d in drivers_top],
                    textposition="auto",
                    textfont=dict(color=PLOTLY_FONT_COLOR, size=11),
                )
            )
            fig_shap.update_layout(
                title="SHAP Feature Contributions (Red = Risk Driver, Green = Protective Buffer)",
                height=360,
                paper_bgcolor=PLOTLY_PAPER_BG,
                plot_bgcolor=PLOTLY_PLOT_BG,
                font=dict(color=PLOTLY_FONT_COLOR),
                xaxis=dict(title="SHAP Value (High-Risk Class)", color=PLOTLY_TICK_COLOR, tickfont=dict(color=PLOTLY_TICK_COLOR), gridcolor=PLOTLY_GRID_COLOR),
                yaxis=dict(color=PLOTLY_TICK_COLOR, tickfont=dict(color=PLOTLY_TICK_COLOR)),
                margin=dict(l=140, r=30, t=45, b=35),
            )
            st.plotly_chart(fig_shap, width="stretch", theme=None)

            render_html("<h4 style=''>💡 Auto-Generated Non-Punitive Welfare Recommendations</h4>")
            recs = generate_recommendations(tier, risk_val, drivers, record.get("pss10_score"))
            priority_colors = {
                "Urgent": ("rgba(239,68,68,0.08)", "#DC2626", "#B91C1C" if is_light else "#FCA5A5"),
                "Recommended": ("rgba(245,158,11,0.09)", "#D97706", "#B45309" if is_light else "#FCD34D"),
                "Preventive": ("rgba(16,185,129,0.09)", "#059669", "#047857" if is_light else "#6EE7B7"),
            }
            for rec in recs:
                bg, border, txt = priority_colors.get(rec["priority"], ("rgba(16,185,129,0.1)", "#10B981", "#6EE7B7"))
                render_html(
                    f"""
                    <div class='recommendation-card' style='background:{bg}; border-left-color:{border};'>
                        <div style='display:flex; justify-content:space-between; align-items:center; margin-bottom:0.35rem;'>
                            <strong style='color:{txt};'>[{rec['priority']}] {rec['action_title']}</strong>
                            <span style='background:rgba(56,189,248,0.14); color:{'#183E29' if is_light else '#7DD3FC'}; padding:3px 9px; border-radius:8px; font-size:0.72rem; font-weight:600;'>{rec['owner']}</span>
                        </div>
                        <p style='margin:0;  font-size:0.88rem;'>{rec['rationale']}</p>
                    </div>
                    """
                )

            render_html("<h4 style=' margin-top:1rem;'>📝 Log Confidential Intervention</h4>")
            with st.form("intervention_form", clear_on_submit=True):
                action = st.text_input("Action Taken", placeholder="e.g., Approved 7-day R&R leave, scheduled confidential counselor check-in")
                status = st.selectbox("Status", ["Outreach Initiated", "Resolved", "Pending"], index=0)
                notes = st.text_area("Confidential Notes", placeholder="Welfare file remarks...", height=75)
                if st.form_submit_button("Save Intervention Log", type="primary", width="stretch"):
                    log_intervention(selected_id, action, status, notes)
                    st.success(f"Intervention saved for {selected_id}.")

            int_logs = get_intervention_logs(selected_id)
            if len(int_logs) > 0:
                render_html("<h5 style=''>📋 Intervention History</h5>")
                st.dataframe(int_logs[["action_taken", "status", "notes", "updated_at"]], width="stretch", hide_index=True)

    st.markdown("---")
    with st.expander("📂 HRMS Batch CSV Integration (Upload & Live ML Scoring)"):
        sample_csv = df[FEATURE_COLS + ["company", "posting_zone"]].head(15).to_csv(index=False)
        st.download_button("⬇️ Download Sample HRMS CSV", sample_csv, file_name="sample_capf_hrms.csv", mime="text/csv")
        uploaded = st.file_uploader("Upload HRMS CSV to run batch risk stratification", type=["csv"])
        if uploaded is not None:
            try:
                up_df = pd.read_csv(uploaded)
                scored_up = predict_batch(up_df)
                st.success(
                    f"Scored {len(scored_up)} records — High Risk: {(scored_up['pred_risk_tier']=='High').sum()}, "
                    f"Moderate: {(scored_up['pred_risk_tier']=='Moderate').sum()}, Low: {(scored_up['pred_risk_tier']=='Low').sum()}"
                )
                st.dataframe(scored_up[["company", "weekly_duty_hours", "days_since_last_leave", "pred_risk_score", "pred_risk_tier"]], width="stretch")
            except Exception as e:
                st.error(f"Could not score uploaded CSV: {e}")


# ============================================================================
# View 5: System Audit — ML Performance, SHAP & Research
# ============================================================================
elif "System Audit" in role:
    render_html("<h1 style='margin:0; '>🔬 System Audit — ML Performance &amp; Research</h1>")
    render_html("<div class='privacy-banner'>Transparent evaluation metrics, Global SHAP feature importance, and peer-reviewed literature grounding.</div>")

    col_m1, col_m2, col_m3 = st.columns(3)
    with col_m1:
        render_kpi_card("Accuracy", f"{metrics['accuracy']*100:.1f}%", "Target: >80%", "#10B981", "Validated", class_name="stagger-1")
    with col_m2:
        render_kpi_card("High-Risk Recall", f"{metrics['high_risk_recall']*100:.1f}%", "Minimizes False Negatives", "#EF4444", "Safety Critical", class_name="stagger-2")
    with col_m3:
        render_kpi_card("Macro F1", f"{metrics['macro_f1']:.3f}", "Balanced 3-Class Score", "#F59E0B", class_name="stagger-3")

    c_a, c_b = st.columns(2)
    with c_a:
        render_html("<h3 style=''>📊 Confusion Matrix</h3>")
        cm = metrics["confusion_matrix"]
        fig_cm = go.Figure(
            data=go.Heatmap(
                z=cm,
                x=["Low", "Moderate", "High"],
                y=["Low", "Moderate", "High"],
                colorscale="Blues",
                texttemplate="%{z}",
                textfont={"size": 14},
            )
        )
        fig_cm.update_layout(
            height=370,
            paper_bgcolor=PLOTLY_PAPER_BG,
            plot_bgcolor=PLOTLY_PLOT_BG,
            font=dict(color=PLOTLY_FONT_COLOR),
            yaxis_autorange="reversed",
            xaxis=dict(title="Predicted", color=PLOTLY_TICK_COLOR, tickfont=dict(color=PLOTLY_TICK_COLOR)),
            yaxis=dict(title="Actual", color=PLOTLY_TICK_COLOR, tickfont=dict(color=PLOTLY_TICK_COLOR)),
        )
        st.plotly_chart(fig_cm, width="stretch", theme=None)

    with c_b:
        render_html("<h3 style=''>📈 Global SHAP Feature Importance</h3>")
        importance = metrics["global_feature_importance"]
        fig_imp = go.Figure(
            go.Bar(
                x=list(importance.values()),
                y=[FEATURE_NAMES_MAP.get(k, k) for k in importance.keys()],
                orientation="h",
                marker_color="#38BDF8",
                text=[f"{v:.4f}" for v in importance.values()],
                textposition="auto",
                textfont=dict(color=PLOTLY_FONT_COLOR, size=11),
            )
        )
        fig_imp.update_layout(
            height=370,
            paper_bgcolor=PLOTLY_PAPER_BG,
            plot_bgcolor=PLOTLY_PLOT_BG,
            font=dict(color=PLOTLY_FONT_COLOR),
            xaxis=dict(title="Mean |SHAP Value|", color=PLOTLY_TICK_COLOR, tickfont=dict(color=PLOTLY_TICK_COLOR), gridcolor=PLOTLY_GRID_COLOR),
            yaxis=dict(color=PLOTLY_TICK_COLOR, tickfont=dict(color=PLOTLY_TICK_COLOR)),
            margin=dict(l=140, r=30, t=25, b=35),
        )
        st.plotly_chart(fig_imp, width="stretch", theme=None)

    render_html("<h3 style=' margin-top:0.5rem;'>📚 Verified Research References</h3>")
    references = [
        ("Sharma, Kesri & Zehra (2024)", "DOI: 10.51470/JEZ.2024.27.2.1977", "Decade analysis of Indian CAPF suicides (~9 lakh personnel; 143 in 2020, 157 in 2021, 136 in 2022, 71 by mid-2023)."),
        ("Military Stigma Review (PMC12768002)", "PubMed Central (40-Study Synthesis)", "Public, self, and institutional stigma prevents ~60% of military personnel from seeking mental health care."),
        ("UK Military Anonymity Study (PMC3532328)", "PubMed Central", "Anonymous screening increased probable PTSD reporting nearly 3× (4.8% vs. 1.7%)."),
        ("Austrian Armed Forces Study (PMC12006935, 2025)", "PubMed Central", "Distrust in data protection directly predicts perceived sensitivity and symptom underreporting."),
        ("Mittal, Mahendra, Sanap & Churi (2022)", "Int. J. Inf. Manag. Data Insights, 2(2): 100110", "Systematic review confirming supervised tree-based ML effectively stratifies workplace stress into Low/Moderate/High tiers."),
        ("Kahfi et al. (2025) & AL-Ali et al.", "IJSECS 5(3) / HR Analytics XAI", "Gradient Boosting paired with SHAP transforms black-box burnout predictions into auditable HR interventions."),
        ("Cohen et al. (1983)", "Perceived Stress Scale (PSS-10)", "Validated 10-item psychological stress scale (0–40 range; items 4, 5, 7, 8 reverse-scored; >=27 high stress)."),
    ]
    for title, venue, impact in references:
        render_html(
            f"""
            <div class='tactical-card' style='padding:0.9rem 1.1rem; margin-bottom:0.55rem;'>
                <div style='font-weight:700; '>{title} <span style='color:{'#183E29' if is_light else '#E6B84C'}; font-weight:600; font-size:0.85rem;'>— {venue}</span></div>
                <div style=' font-size:0.86rem; margin-top:0.2rem;'>{impact}</div>
            </div>
            """
        )

# Footer
st.markdown("---")
render_html(
    f"<div style='text-align:center; color:#64748B; font-size:0.82rem;'>"
    f"SAHAYAK-AI v2.0 | Privacy-First CAPF Welfare Intelligence | Local Offline Runtime ({dt.datetime.now().strftime('%Y-%m-%d %H:%M')})</div>"
)