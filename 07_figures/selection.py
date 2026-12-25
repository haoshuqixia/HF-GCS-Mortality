"""Order the paired sensitivity estimates and identify unavailable comparisons."""

from display import *
sections = [('Primary analysis', [('M2', 'Complete cases (Model 2)')]), ('GCS measurement and timing', [('Strict windows', 'First <6 h and last ≥18 h'), ('Raw integer', 'Raw integer GCS scores'), ('Actual span', 'Actual span ≥12 h'), ('Four hours', '≥4 hourly bins with GCS'), ('Five hours', '≥5 hourly bins with GCS'), ('V2 tolerance 1', 'Exit time tolerance of 1 h')]), ('Clinical population restrictions', [('No brain or arrest', 'No brain injury or arrest code'), ('No postoperative', 'No postoperative indicator'), ('No cardiac surgery ICU', 'Excluding cardiac surgery ICUs'), ('Non-elective', 'No elective admission flag')]), ('Treatment and disease severity', [('No ventilation or sedation', 'No ventilation or sedation record'), ('No prior support', 'No support by index assessment'), ('SOFA S2', 'Non-neurological SOFA (S2)')]), ('Missing data and selection bias', [('MI50', 'Multiple imputation (50 sets)'), ('A Joint 1%', 'Selection weighting (1st–99th)')])]

def expanded(R):
    rows = []
    for d in 'me':
        for sec, items in sections:
            for k, label in items:
                a = 'Aligned Joint 1%' if d == 'e' and k == 'A Joint 1%' else k
                y = R['Fig6'].query('db==@d and analysis==@a')
                if y.empty:
                    y = R['Associations'].query('db==@d and grp==2 and ref==0 and analysis==@a')
                assert len(y) == 1
                rows.append(dict(section=sec, label=label, **y.iloc[0][['db', 'analysis', 'total', 'deaths', 'OR', 'lo', 'hi', 'p', 'rd', 'rd_lo', 'rd_hi']].to_dict()))
    z = pd.DataFrame(rows)
    assert len(z) == 32 and z.OR.isna().sum() == 1
    return z
