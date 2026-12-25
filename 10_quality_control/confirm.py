"""Compare robust regression and competing-risk estimates with the R implementations."""

from model import *
a = json.loads((D / 'verify.json').read_text())
save([dict(db=r['db'], cols=' '.join(r['predictors'])) for r in a], 'check_list', D)
subprocess.run(['Rscript', '--vanilla', Path(__file__).with_suffix('.R')], check=True)
err = []
for j, o in enumerate(a, 1):
    b, se = [np.array(o[k]) for k in ['b', 'se']]
    c = norm.ppf(0.975)
    u = read('cmp' + str(j), D)
    z = read('risk' + str(j), D)
    data = dict(b=b, se=se, OR=np.exp(b), lo=np.exp(b - c * se), hi=np.exp(b + c * se), p=2 * norm.sf(abs(b / se)), risk=o['risk'], rd=o['rd'])
    err.append(dict(db=o['db'], model=o['tag'], **{k: np.max(np.abs((z if k in ['risk', 'rd'] else u)[k] - w)) for k, w in data.items()}))
save(err, 'R_check', Q)
print(pd.DataFrame(err).select_dtypes('number').max())
g = read('Gray')
r = []
for d in 'me':
    a = read(d + 'gray_check', D)
    u = g[g.db == d].iloc[0]
    b = read('Outcomes')
    b = b[(b.db == d) & (b.cohort == 'Eligible')].rate
    r.append(dict(db=d, python_stat=u.chi2, R_stat=a.test.iloc[0], delta=abs(u.chi2 - a.test.iloc[0]), p=chi2.sf(a.test.iloc[0], 3), endpoint_error=max(abs(b.to_numpy() - a.endpoint.to_numpy()))))
print(r)
save(r, 'Gray_check', Q)
