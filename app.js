// State variables
        let offers = [];
        let savedSearches = [];
        let activeTab = 'all'; // all, new, favorite, applied, hidden
        let selectedContracts = new Set();
        let selectedJob = null;

        // Normalization helper for accent-insensitive search
        function normalizeText(text) {
            if (!text) return '';
            return text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
        }

        // Initialize App
        function init() {
            // Load from LocalStorage or seed with INITIAL_OFFERS
            const stored = localStorage.getItem('ej_offers');
            if (stored) {
                try {
                    offers = JSON.parse(stored);
                } catch(e) {
                    console.error("Error parsing LocalStorage ej_offers, resetting to seed", e);
                    offers = [...INITIAL_OFFERS];
                }
            } else {
                offers = [...INITIAL_OFFERS];
                saveToStorage();
            }

            // Load saved searches
            const storedSearches = localStorage.getItem('ej_saved_searches');
            if (storedSearches) {
                try {
                    savedSearches = JSON.parse(storedSearches);
                } catch(e) {
                    console.error("Error parsing LocalStorage ej_saved_searches", e);
                    savedSearches = [];
                }
            }

            // Setup listeners
            setupEventListeners();
            
            // Render contract filter checklist & UI
            buildContractFilter();
            renderSavedSearches();
            render();
        }

        function saveToStorage() {
            localStorage.setItem('ej_offers', JSON.stringify(offers));
            updateHeaderStats();
        }

        function updateHeaderStats() {
            document.getElementById('stat-total-val').textContent = offers.filter(o => !o.isHidden).length;
            document.getElementById('stat-new-val').textContent = offers.filter(o => o.isNew && !o.isHidden).length;
            document.getElementById('stat-applied-val').textContent = offers.filter(o => o.isApplied && !o.isHidden).length;
        }

        function setupEventListeners() {
            // Saved searches button
            document.getElementById('btn-save-current-search').addEventListener('click', saveCurrentSearch);

            // Gemini API Key & actions
            document.getElementById('btn-save-gemini-key').addEventListener('click', () => {
                const val = document.getElementById('gemini-api-key-input').value.trim();
                if (val) {
                    localStorage.setItem('ej_gemini_key', val);
                    checkGeminiKey();
                }
            });
            document.getElementById('gemini-model-select').addEventListener('change', (e) => {
                localStorage.setItem('ej_gemini_model', e.target.value);
            });
            document.getElementById('btn-change-api-key').addEventListener('click', () => {
                const val = prompt("Saisir votre nouvelle clé API Gemini :");
                if (val !== null && val.trim() !== '') {
                    localStorage.setItem('ej_gemini_key', val.trim());
                    checkGeminiKey();
                }
            });
            document.getElementById('btn-gemini-analyze').addEventListener('click', runGeminiAnalysis);
            document.getElementById('btn-gemini-write-lm').addEventListener('click', runGeminiCoverLetter);

            // Sidebar Inputs
            document.getElementById('search-input').addEventListener('input', render);
            document.getElementById('impose-input').addEventListener('input', render);
            document.getElementById('exclude-input').addEventListener('input', render);
            document.getElementById('location-input').addEventListener('input', render);
            
            // Sort
            document.getElementById('sort-select').addEventListener('change', render);

            // Tabs/Toolbar
            document.querySelectorAll('.tab-btn').forEach(btn => {
                btn.addEventListener('click', (e) => {
                    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
                    btn.classList.add('active');
                    activeTab = btn.dataset.tab;
                    render();
                });
            });

            // Global Actions
            document.getElementById('btn-mark-all-read').addEventListener('click', () => {
                offers.forEach(o => o.isNew = false);
                saveToStorage();
                render();
            });

            document.getElementById('btn-export-backup').addEventListener('click', exportBackup);
            document.getElementById('btn-clear-db').addEventListener('click', () => {
                if (confirm("Êtes-vous sûr de vouloir vider TOUTES les offres de la base ? Cette action est irréversible (sauf si vous avez une sauvegarde).")) {
                    offers = [];
                    saveToStorage();
                    buildContractFilter();
                    render();
                }
            });

            // Drawer Close
            document.getElementById('drawer-close-btn').addEventListener('click', closeDrawer);
            document.getElementById('drawer-backdrop').addEventListener('click', closeDrawer);

            // Drawer offer status buttons
            document.getElementById('drawer-fav-btn').addEventListener('click', () => {
                if (selectedJob) {
                    toggleStatus(selectedJob.id, 'isFavorite');
                    updateDrawerButtons();
                }
            });
            document.getElementById('drawer-app-btn').addEventListener('click', () => {
                if (selectedJob) {
                    toggleStatus(selectedJob.id, 'isApplied');
                    updateDrawerButtons();
                }
            });
            document.getElementById('drawer-hide-btn').addEventListener('click', () => {
                if (selectedJob) {
                    toggleStatus(selectedJob.id, 'isHidden');
                    closeDrawer();
                }
            });

            // Import File Handler
            const fileInput = document.getElementById('file-input');
            fileInput.addEventListener('change', handleFileSelect);

            const dropZone = document.getElementById('drop-zone');
            dropZone.addEventListener('dragover', (e) => {
                e.preventDefault();
                dropZone.style.borderColor = 'var(--primary)';
                dropZone.style.background = 'rgba(99, 102, 241, 0.1)';
            });
            dropZone.addEventListener('dragleave', () => {
                dropZone.style.borderColor = 'var(--border-color)';
                dropZone.style.background = 'rgba(17, 24, 39, 0.4)';
            });
            dropZone.addEventListener('drop', (e) => {
                e.preventDefault();
                dropZone.style.borderColor = 'var(--border-color)';
                dropZone.style.background = 'rgba(17, 24, 39, 0.4)';
                
                if (e.dataTransfer.files.length > 0) {
                    const file = e.dataTransfer.files[0];
                    processImportFile(file);
                }
            });
        }

        // Extract contract types & build filters sidebar
        function buildContractFilter() {
            const contractCounts = {};
            offers.forEach(o => {
                if (!o.isHidden) {
                    const key = o.contract || 'N/A';
                    contractCounts[key] = (contractCounts[key] || 0) + 1;
                }
            });

            const container = document.getElementById('contract-filter-list');
            container.innerHTML = '';
            
            // Sort by count descending
            const sortedContracts = Object.keys(contractCounts).sort((a,b) => contractCounts[b] - contractCounts[a]);

            sortedContracts.forEach(contract => {
                const item = document.createElement('div');
                item.className = 'contract-item';
                
                const checkboxLabel = document.createElement('label');
                checkboxLabel.className = 'checkbox-container';
                
                const checkbox = document.createElement('input');
                checkbox.type = 'checkbox';
                checkbox.value = contract;
                checkbox.checked = selectedContracts.has(contract);
                checkbox.addEventListener('change', (e) => {
                    if (e.target.checked) {
                        selectedContracts.add(contract);
                    } else {
                        selectedContracts.delete(contract);
                    }
                    render();
                });

                checkboxLabel.appendChild(checkbox);
                checkboxLabel.appendChild(document.createTextNode(contract));
                
                const countBadge = document.createElement('span');
                countBadge.className = 'contract-count';
                countBadge.textContent = contractCounts[contract];

                item.appendChild(checkboxLabel);
                item.appendChild(countBadge);
                container.appendChild(item);
            });
        }

        // Dynamic HTML Parser (JS DOMParser)
        function parseHTMLContent(htmlText) {
            const parser = new DOMParser();
            const doc = parser.parseFromString(htmlText, "text/html");
            const jobElements = doc.querySelectorAll('li[id^="job_"]');
            const parsedJobs = [];

            jobElements.forEach(el => {
                const id = el.id.replace('job_', '');
                
                // Title and Detail Link
                const titleLink = el.querySelector('h2 a[href*="/detail-offre/"]');
                const title = titleLink ? titleLink.textContent.trim() : '';
                const detailLink = titleLink ? titleLink.getAttribute('href') : '';
                
                // Company
                const companyLink = el.querySelector('.ff-gt-pressura-light a');
                const company = companyLink ? companyLink.textContent.trim() : '';
                const companyText = el.querySelector('.ff-gt-pressura-light');
                const companyName = company || (companyText ? companyText.textContent.trim() : '');

                // Logo
                const img = el.querySelector('img');
                let logo = img ? img.getAttribute('src') : '';
                if (!logo) {
                    const textLogoDiv = el.querySelector('div[class*="text-white bg-ej"]');
                    if (textLogoDiv) {
                        logo = 'TEXT:' + textLogoDiv.textContent.trim();
                    }
                }

                // Date
                let publishedDate = '';
                const paragraphs = el.querySelectorAll('p');
                for (const p of paragraphs) {
                    if (p.textContent.includes('Publi')) {
                        const match = p.textContent.match(/(\d{2}\/\d{2}\/\d{4})/);
                        if (match) {
                            publishedDate = match[1];
                            break;
                        }
                    }
                }

                // DL characteristics
                let contract = '';
                let location = '';
                let education = '';
                const dts = el.querySelectorAll('dt');
                dts.forEach(dt => {
                    const label = dt.textContent.trim();
                    const dd = dt.nextElementSibling;
                    if (dd && dd.tagName === 'DD') {
                        const val = dd.textContent.trim();
                        if (label.includes('Contrat')) {
                            contract = val;
                        } else if (label.includes('Localisation')) {
                            location = val;
                        } else if (label.includes('études') || label.includes('tudes')) {
                            education = val;
                        }
                    }
                });

                // Missions
                const aside = el.querySelector('aside.mission-collapse, aside[id^="missions"]');
                let missions = '';
                if (aside) {
                    let clone = aside.cloneNode(true);
                    clone.querySelectorAll('br').forEach(br => br.replaceWith('\\n'));
                    clone.querySelectorAll('li').forEach(li => li.replaceWith('\\n- ' + li.textContent.trim()));
                    missions = clone.textContent.trim();
                }

                if (title) {
                    parsedJobs.push({
                        id: id,
                        title: title,
                        company: companyName || 'Inconnu',
                        logo: logo,
                        published_date: publishedDate,
                        contract: contract || 'N/A',
                        location: location || 'Non spécifié',
                        education: education || 'Non spécifié',
                        missions: missions || 'Aucune description fournie.',
                        url: detailLink ? (detailLink.startsWith('http') ? detailLink : 'https://www.engagement-jeunes.com' + detailLink) : null
                    });
                }
            });

            return parsedJobs;
        }

        function handleFileSelect(e) {
            if (e.target.files.length > 0) {
                processImportFile(e.target.files[0]);
            }
        }

        function processImportFile(file) {
            const label = document.getElementById('import-text-label');
            label.textContent = "Lecture du fichier...";

            const reader = new FileReader();
            reader.onload = function(e) {
                try {
                    const text = e.target.result;
                    const newOffers = parseHTMLContent(text);
                    
                    if (newOffers.length === 0) {
                        alert("Aucune offre trouvée dans ce fichier. Assurez-vous d'avoir glissé le fichier HTML de la liste des offres.");
                        label.textContent = "Glissez ou cliquez pour importer un HTML";
                        return;
                    }

                    // Merge logic
                    let addedCount = 0;
                    let updatedCount = 0;

                    newOffers.forEach(newO => {
                        const existingIdx = offers.findIndex(o => o.id === newO.id);
                        if (existingIdx === -1) {
                            // Brand new offer
                            offers.push({
                                ...newO,
                                isNew: true,
                                isFavorite: false,
                                isApplied: false,
                                isHidden: false,
                                importedAt: Date.now()
                            });
                            addedCount++;
                        } else {
                            // Update existing fields (in case updated) but preserve state flags
                            offers[existingIdx] = {
                                ...offers[existingIdx],
                                ...newO
                            };
                            updatedCount++;
                        }
                    });

                    saveToStorage();
                    buildContractFilter();
                    render();

                    label.textContent = `Succès ! +${addedCount} nouvelles, ${updatedCount} mises à jour`;
                    setTimeout(() => {
                        label.textContent = "Glissez ou cliquez pour importer un HTML";
                    }, 4000);

                } catch (err) {
                    console.error(err);
                    alert("Erreur lors de l'analyse du fichier : " + err.message);
                    label.textContent = "Erreur lors de l'import";
                }
            };
            reader.readAsText(file, "utf-8");
        }

        function exportBackup() {
            const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(offers, null, 2));
            const downloadAnchor = document.createElement('a');
            downloadAnchor.setAttribute("href", dataStr);
            downloadAnchor.setAttribute("download", `sauvegarde_offres_${new Date().toISOString().slice(0,10)}.json`);
            document.body.appendChild(downloadAnchor);
            downloadAnchor.click();
            downloadAnchor.remove();
        }

        // Helper functions for Saved Searches
        function renderSavedSearches() {
            const container = document.getElementById('saved-searches-list');
            container.innerHTML = '';

            if (savedSearches.length === 0) {
                container.innerHTML = '<div style="font-size:0.75rem;color:var(--text-dark);font-style:italic;text-align:center;padding:0.25rem;">Aucune recherche</div>';
                return;
            }

            savedSearches.forEach(search => {
                const item = document.createElement('div');
                item.className = 'saved-search-item';
                item.addEventListener('click', () => applySavedSearch(search.id));

                const nameSpan = document.createElement('span');
                nameSpan.className = 'saved-search-name';
                nameSpan.textContent = search.name;
                nameSpan.title = search.name;

                const deleteBtn = document.createElement('button');
                deleteBtn.className = 'btn-delete-search';
                deleteBtn.innerHTML = '&times;';
                deleteBtn.title = "Supprimer cette recherche";
                deleteBtn.addEventListener('click', (e) => {
                    e.stopPropagation();
                    deleteSavedSearch(search.id);
                });

                item.appendChild(nameSpan);
                item.appendChild(deleteBtn);
                container.appendChild(item);
            });
        }

        function saveCurrentSearch() {
            const name = prompt("Nom de la recherche à sauvegarder (ex: 'CDI Paris', 'Alternance Python') :");
            if (!name || name.trim() === '') return;

            const newSearch = {
                id: Date.now().toString(),
                name: name.trim(),
                search: document.getElementById('search-input').value,
                impose: document.getElementById('impose-input').value,
                exclude: document.getElementById('exclude-input').value,
                location: document.getElementById('location-input').value,
                contracts: Array.from(selectedContracts),
                sortBy: document.getElementById('sort-select').value
            };

            savedSearches.push(newSearch);
            localStorage.setItem('ej_saved_searches', JSON.stringify(savedSearches));
            renderSavedSearches();
        }

        function deleteSavedSearch(id) {
            savedSearches = savedSearches.filter(s => s.id !== id);
            localStorage.setItem('ej_saved_searches', JSON.stringify(savedSearches));
            renderSavedSearches();
        }

        function applySavedSearch(id) {
            const search = savedSearches.find(s => s.id === id);
            if (!search) return;

            // Set inputs
            document.getElementById('search-input').value = search.search || '';
            document.getElementById('impose-input').value = search.impose || '';
            document.getElementById('exclude-input').value = search.exclude || '';
            document.getElementById('location-input').value = search.location || '';
            
            // Set contracts Set
            selectedContracts = new Set(search.contracts || []);
            
            // Update checkbox UI
            document.querySelectorAll('#contract-filter-list input[type="checkbox"]').forEach(cb => {
                cb.checked = selectedContracts.has(cb.value);
            });

            // Set sort dropdown
            document.getElementById('sort-select').value = search.sortBy || 'date-desc';

            render();
        }

        // Gemini AI Assistant Helper Functions
        function checkGeminiKey() {
            const key = localStorage.getItem('ej_gemini_key');
            if (key) {
                document.getElementById('gemini-key-alert').style.display = 'none';
                document.getElementById('gemini-actions-container').style.display = 'block';
                
                // Restore model from LocalStorage
                const storedModel = localStorage.getItem('ej_gemini_model') || 'gemini-3.5-flash';
                document.getElementById('gemini-model-select').value = storedModel;
            } else {
                document.getElementById('gemini-key-alert').style.display = 'block';
                document.getElementById('gemini-actions-container').style.display = 'none';
            }
        }

        async function callGeminiAPI(prompt, systemInstruction = '') {
            const key = localStorage.getItem('ej_gemini_key');
            if (!key) return null;

            const model = document.getElementById('gemini-model-select').value;
            const url = `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${key}`;
            
            const payload = {
                contents: [
                    {
                        parts: [{ text: prompt }]
                    }
                ],
                generationConfig: {
                    temperature: 0.3
                }
            };

            if (systemInstruction) {
                payload.systemInstruction = {
                    parts: [{ text: systemInstruction }]
                };
            }

            const response = await fetch(url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(payload)
            });

            if (!response.ok) {
                const errData = await response.json().catch(() => ({}));
                throw new Error(errData.error?.message || `HTTP ${response.status}`);
            }

            const data = await response.json();
            return data.candidates?.[0]?.content?.parts?.[0]?.text || '';
        }

        async function runGeminiAnalysis() {
            if (!selectedJob) return;

            const outputBox = document.getElementById('gemini-output-box');
            const loading = document.getElementById('gemini-loading');
            const content = document.getElementById('gemini-output-content');

            outputBox.style.display = 'block';
            loading.style.display = 'flex';
            content.innerHTML = '';

            const systemInstruction = "Tu es un assistant de recrutement expert. Ton but est d'analyser de façon constructive la pertinence d'une offre d'emploi pour le candidat Quentin Waroquet, d'après son CV.";
            const prompt = `Voici le CV de Quentin Waroquet:
${CV_TEXT}

Voici l'offre d'emploi à analyser:
Titre: ${selectedJob.title}
Entreprise: ${selectedJob.company}
Contrat: ${selectedJob.contract}
Localisation: ${selectedJob.location}
Niveau d'études: ${selectedJob.education}
Description/Missions:
${selectedJob.missions}

Fais une analyse constructive et donne une recommandation structurée. Retourne uniquement du code HTML propre à insérer dans une page, sans les balises <html> ni <body>, contenant :
1. Une boîte de recommandation avec une classe CSS "gemini-badge gemini-badge-green" pour [À POSTULER ABSOLUMENT] si le profil colle très bien, "gemini-badge gemini-badge-orange" pour [INTÉRESSANT] si cela correspond en partie, ou "gemini-badge gemini-badge-red" pour [PEU ADAPTÉ] si les compétences requises s'écartent trop du CV de Quentin.
2. Une section "<h4>Pourquoi l'offre correspond (Points Forts)</h4>" contenant une liste <ul> des correspondances fortes de compétences techniques.
3. Une section "<h4>Points de vigilance / Écarts</h4>" contenant une liste <ul> des technos absentes du CV ou de décalage géographique/niveau.
4. Une section "<h4>Conseil pour postuler</h4>" contenant un court paragraphe avec un argument clé à mettre en valeur.`;

            try {
                const text = await callGeminiAPI(prompt, systemInstruction);
                loading.style.display = 'none';
                
                let cleanHTML = text.trim();
                if (cleanHTML.startsWith('```html')) {
                    cleanHTML = cleanHTML.substring(7);
                }
                if (cleanHTML.endsWith('```')) {
                    cleanHTML = cleanHTML.substring(0, cleanHTML.length - 3);
                }
                content.innerHTML = cleanHTML;
            } catch (err) {
                loading.style.display = 'none';
                content.innerHTML = `<p style="color:#EF4444;font-weight:600;">Erreur lors de l'appel Gemini : ${err.message}</p>
                <div class="copy-key-btn-container">
                    <button class="btn-action-global" id="btn-reset-key" style="font-size:0.75rem;padding:0.25rem 0.5rem;background:rgba(239, 68, 68, 0.1);">Réinitialiser la clé API</button>
                </div>`;
                document.getElementById('btn-reset-key').addEventListener('click', () => {
                    localStorage.removeItem('ej_gemini_key');
                    checkGeminiKey();
                    outputBox.style.display = 'none';
                });
            }
        }

        async function runGeminiCoverLetter() {
            if (!selectedJob) return;

            const outputBox = document.getElementById('gemini-output-box');
            const loading = document.getElementById('gemini-loading');
            const content = document.getElementById('gemini-output-content');

            outputBox.style.display = 'block';
            loading.style.display = 'flex';
            content.innerHTML = '';

            const prompt = `Rédige une lettre de motivation personnalisée pour Quentin Waroquet pour l'offre suivante :
Titre du poste: ${selectedJob.title}
Entreprise: ${selectedJob.company}
Contrat: ${selectedJob.contract}
Localisation: ${selectedJob.location}
Description de l'offre:
${selectedJob.missions}

Voici le CV de Quentin Waroquet:
${CV_TEXT}

Voici deux exemples de ses lettres de motivation précédentes pour t'inspirer de ses coordonnées, de son style, de sa signature et de sa structure (garde les mêmes coordonnées en en-tête !) :
Exemple 1:
${LM1_TEXT}

Exemple 2:
${LM2_TEXT}

Génère une lettre de motivation moderne, percutante et professionnelle. Remplis correctement le destinataire avec le nom de l'entreprise s'il est connu, mets la date du jour, et adapte le contenu pour lier les compétences de Quentin (Data Engineer, Big Data, Python, Spark, etc.) aux besoins de l'offre.
Retourne uniquement la lettre au format texte brut, prête à être copiée.`;

            try {
                const text = await callGeminiAPI(prompt);
                loading.style.display = 'none';
                
                content.innerHTML = `
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.5rem;">
                        <h4 style="margin:0;">Lettre de motivation générée</h4>
                        <button class="btn-action-global" style="font-size:0.75rem; padding:0.25rem 0.5rem;" id="btn-copy-lm">Copier</button>
                    </div>
                    <textarea id="gemini-lm-textarea" class="input-text" style="width:100%; height:320px; font-family:monospace; font-size:0.75rem; background:rgba(17,24,39,0.8); color:var(--text-main); border-color:var(--border-color); padding:0.5rem; resize:vertical;">${text}</textarea>
                `;

                document.getElementById('btn-copy-lm').addEventListener('click', () => {
                    const ta = document.getElementById('gemini-lm-textarea');
                    ta.select();
                    document.execCommand('copy');
                    const btn = document.getElementById('btn-copy-lm');
                    btn.textContent = 'Copié !';
                    setTimeout(() => btn.textContent = 'Copier', 2000);
                });
            } catch (err) {
                loading.style.display = 'none';
                content.innerHTML = `<p style="color:#EF4444;font-weight:600;">Erreur lors de l'appel Gemini : ${err.message}</p>
                <div class="copy-key-btn-container">
                    <button class="btn-action-global" id="btn-reset-key-lm" style="font-size:0.75rem;padding:0.25rem 0.5rem;background:rgba(239, 68, 68, 0.1);">Réinitialiser la clé API</button>
                </div>`;
                document.getElementById('btn-reset-key-lm').addEventListener('click', () => {
                    localStorage.removeItem('ej_gemini_key');
                    checkGeminiKey();
                    outputBox.style.display = 'none';
                });
            }
        }

        // Render card listings
        function render() {
            const grid = document.getElementById('offers-grid');
            grid.innerHTML = '';

            // Inputs value
            const query = normalizeText(document.getElementById('search-input').value);
            
            // Strict keywords to impose (all must match)
            const imposeRaw = document.getElementById('impose-input').value;
            const imposeKeywords = imposeRaw.split(',').map(k => normalizeText(k.trim())).filter(k => k.length > 0);
            
            // Keywords to exclude (any will exclude)
            const excludeRaw = document.getElementById('exclude-input').value;
            const excludeKeywords = excludeRaw.split(',').map(k => normalizeText(k.trim())).filter(k => k.length > 0);

            const locationQuery = normalizeText(document.getElementById('location-input').value);

            // Filter offers
            let filtered = offers.filter(job => {
                // Tab filter
                if (activeTab === 'new' && (!job.isNew || job.isHidden)) return false;
                if (activeTab === 'favorite' && (!job.isFavorite || job.isHidden)) return false;
                if (activeTab === 'applied' && (!job.isApplied || job.isHidden)) return false;
                if (activeTab === 'hidden' && !job.isHidden) return false;
                if (activeTab !== 'hidden' && job.isHidden) return false; // Default: hide hidden jobs in other tabs

                // Global search query (title, company, missions)
                const titleNorm = normalizeText(job.title);
                const companyNorm = normalizeText(job.company);
                const descNorm = normalizeText(job.missions);
                const locNorm = normalizeText(job.location);

                if (query) {
                    const matchesQuery = titleNorm.includes(query) || 
                                         companyNorm.includes(query) || 
                                         descNorm.includes(query) || 
                                         locNorm.includes(query);
                    if (!matchesQuery) return false;
                }

                // Must-Have Keywords (Imposer)
                if (imposeKeywords.length > 0) {
                    const matchesAll = imposeKeywords.every(k => 
                        titleNorm.includes(k) || descNorm.includes(k) || companyNorm.includes(k)
                    );
                    if (!matchesAll) return false;
                }

                // Exclude Keywords
                if (excludeKeywords.length > 0) {
                    const matchesAnyExclude = excludeKeywords.some(k => 
                        titleNorm.includes(k) || descNorm.includes(k) || companyNorm.includes(k)
                    );
                    if (matchesAnyExclude) return false;
                }

                // Location Filter
                if (locationQuery) {
                    if (!locNorm.includes(locationQuery)) return false;
                }

                // Contract Filter
                if (selectedContracts.size > 0) {
                    if (!selectedContracts.has(job.contract)) return false;
                }

                return true;
            });

            // Sort
            const sortBy = document.getElementById('sort-select').value;
            filtered.sort((a, b) => {
                if (sortBy === 'date-desc') {
                    // published date parsing DD/MM/YYYY
                    const parseDate = str => {
                        if (!str) return 0;
                        const parts = str.split('/');
                        return new Date(parts[2], parts[1]-1, parts[0]).getTime();
                    };
                    return parseDate(b.published_date) - parseDate(a.published_date);
                } else if (sortBy === 'date-asc') {
                    const parseDate = str => {
                        if (!str) return 0;
                        const parts = str.split('/');
                        return new Date(parts[2], parts[1]-1, parts[0]).getTime();
                    };
                    return parseDate(a.published_date) - parseDate(b.published_date);
                } else if (sortBy === 'title-asc') {
                    return a.title.localeCompare(b.title);
                } else if (sortBy === 'company-asc') {
                    return a.company.localeCompare(b.company);
                }
                return 0;
            });

            // Update filtered count badge
            document.getElementById('stat-filtered-val').textContent = filtered.length;

            // Render count
            if (filtered.length === 0) {
                grid.innerHTML = `
                    <div class="empty-state">
                        <h3>Aucune offre ne correspond à vos critères</h3>
                        <p>Essayez de modifier vos filtres ou d'importer de nouvelles offres.</p>
                    </div>
                `;
                return;
            }

            filtered.forEach(job => {
                const card = document.createElement('article');
                card.className = `job-card ${job.isHidden ? 'is-hidden' : ''}`;
                card.id = `card-${job.id}`;

                // logo section
                let logoHtml = '';
                if (job.logo && job.logo.startsWith('TEXT:')) {
                    const text = job.logo.replace('TEXT:', '');
                    logoHtml = `<div class="company-logo-text">${text}</div>`;
                } else if (job.logo) {
                    logoHtml = `
                        <div class="company-logo">
                            <img src="${job.logo}" alt="${job.company} logo" onerror="this.outerHTML='<div class=&quot;company-logo-text&quot;>${job.company.slice(0,2)}</div>'">
                        </div>
                    `;
                } else {
                    logoHtml = `<div class="company-logo-text">${job.company.slice(0,2)}</div>`;
                }

                // Status badges list
                let statusBadges = '';
                if (job.isNew) statusBadges += `<span class="status-pill pill-new">Nouveau</span>`;
                if (job.isFavorite) statusBadges += `<span class="status-pill pill-favorite">Favori</span>`;
                if (job.isApplied) statusBadges += `<span class="status-pill pill-applied">Postulé</span>`;

                // Highlighted Title if impose keywords exist
                let displayTitle = job.title;
                if (imposeKeywords.length > 0) {
                    imposeKeywords.forEach(k => {
                        const regex = new RegExp(`(${k})`, 'gi');
                        displayTitle = displayTitle.replace(regex, '<mark class="hl-impose">$1</mark>');
                    });
                }

                card.innerHTML = `
                    <div class="card-status-badges">${statusBadges}</div>
                    <div class="card-header">
                        ${logoHtml}
                        <div class="header-info">
                            <div class="company-name" title="${job.company}">${job.company}</div>
                            <h3 class="job-title" onclick="openJob('${job.id}')">${displayTitle}</h3>
                        </div>
                    </div>
                    <div class="card-body">
                        <div class="badges-row">
                            <span class="badge badge-contract ${job.contract}">${job.contract}</span>
                            <span class="badge badge-location" title="${job.location}">📍 ${job.location}</span>
                            <span class="badge badge-education" title="${job.education}">🎓 ${job.education}</span>
                        </div>
                        <p class="mission-snippet">${job.missions}</p>
                    </div>
                    <div class="card-footer">
                        <span class="published-date">Publié le ${job.published_date || 'N/A'}</span>
                        <div class="card-actions">
                            <button class="btn-icon action-favorite ${job.isFavorite ? 'active' : ''}" onclick="event.stopPropagation(); toggleStatus('${job.id}', 'isFavorite')" title="Favori">★</button>
                            <button class="btn-icon action-applied ${job.isApplied ? 'active' : ''}" onclick="event.stopPropagation(); toggleStatus('${job.id}', 'isApplied')" title="Marquer comme postulé">✔</button>
                            <button class="btn-icon action-hide" onclick="event.stopPropagation(); toggleStatus('${job.id}', 'isHidden')" title="Masquer l'offre">🗑</button>
                        </div>
                    </div>
                `;

                grid.appendChild(card);
            });
        }

        function toggleStatus(id, field) {
            const job = offers.find(o => o.id === id);
            if (job) {
                job[field] = !job[field];
                
                // If we mark it read, remove the new badge
                if (field === 'isFavorite' || field === 'isApplied') {
                    job.isNew = false;
                }

                saveToStorage();
                render();
            }
        }

        function openJob(id) {
            const job = offers.find(o => o.id === id);
            if (!job) return;

            selectedJob = job;
            
            // Mark read when opening
            if (job.isNew) {
                job.isNew = false;
                saveToStorage();
            }

            // Populate drawer
            document.getElementById('drawer-company-name').textContent = job.company;
            document.getElementById('drawer-job-title').textContent = job.title;
            
            // Badges
            const badgesContainer = document.getElementById('drawer-badges-container');
            badgesContainer.innerHTML = `
                <span class="badge badge-contract ${job.contract}">${job.contract}</span>
                <span class="badge badge-location">📍 ${job.location}</span>
                <span class="badge badge-education">🎓 ${job.education}</span>
            `;

            // Logo
            const logoContainer = document.getElementById('drawer-logo-container');
            logoContainer.innerHTML = '';
            if (job.logo && job.logo.startsWith('TEXT:')) {
                const text = job.logo.replace('TEXT:', '');
                logoContainer.innerHTML = `<div class="company-logo-text" style="width:100%;height:100%;font-size:1.5rem;">${text}</div>`;
            } else if (job.logo) {
                logoContainer.innerHTML = `<img src="${job.logo}" alt="${job.company} logo">`;
            } else {
                logoContainer.innerHTML = `<div class="company-logo-text" style="width:100%;height:100%;font-size:1.5rem;">${job.company.slice(0,2)}</div>`;
            }

            // Missions text
            const descDiv = document.getElementById('drawer-description');
            descDiv.textContent = job.missions;

            // Highlight keywords in drawer description
            const imposeRaw = document.getElementById('impose-input').value;
            const keywords = imposeRaw.split(',').map(k => k.trim()).filter(k => k.length > 0);
            if (keywords.length > 0) {
                let text = descDiv.innerHTML;
                keywords.forEach(k => {
                    const regex = new RegExp(`(${k})`, 'gi');
                    text = text.replace(regex, '<mark class="hl-impose">$1</mark>');
                });
                descDiv.innerHTML = text;
            }

            // Link
            const applyLink = document.getElementById('drawer-apply-link');
            if (job.url) {
                applyLink.setAttribute('href', job.url);
                applyLink.style.display = 'block';
            } else {
                applyLink.style.display = 'none';
            }

            updateDrawerButtons();

            // Reset Gemini assistant display
            checkGeminiKey();
            document.getElementById('gemini-output-box').style.display = 'none';
            document.getElementById('gemini-output-content').innerHTML = '';

            // Open drawer
            document.getElementById('drawer-backdrop').classList.add('open');
            document.getElementById('drawer').classList.add('open');
        }

        function closeDrawer() {
            document.getElementById('drawer-backdrop').classList.remove('open');
            document.getElementById('drawer').classList.remove('open');
            selectedJob = null;
        }

        function updateDrawerButtons() {
            if (!selectedJob) return;
            
            const favBtn = document.getElementById('drawer-fav-btn');
            const appBtn = document.getElementById('drawer-app-btn');

            if (selectedJob.isFavorite) favBtn.classList.add('active');
            else favBtn.classList.remove('active');

            if (selectedJob.isApplied) appBtn.classList.add('active');
            else appBtn.classList.remove('active');
        }

        // Run
        window.addEventListener('DOMContentLoaded', init);
