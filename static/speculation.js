if (HTMLScriptElement.supports?.('speculationrules')) {
    const linkRule = (paths) => ({
        where: {
            and: [
                { href_matches: paths },
                { not: { selector_matches: '[download], [target]:not([target="_self"])' } },
            ],
        },
        eagerness: 'moderate',
    });
    const rules = document.createElement('script');
    rules.type = 'speculationrules';
    rules.textContent = JSON.stringify({
        prerender: [linkRule(['/', '/writings/', '/writings/static-sites/', '/writings/things-i-love/'])],
        prefetch: [linkRule(['/tovah/', '/projects/'])],
    });
    document.head.append(rules);
}
