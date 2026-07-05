// Database seed injection
const INITIAL_OFFERS = [];

// Candidate Context Injection
const CV_TEXT = `Résumé
je conçois et déploie des 
architectures de données robustes 
et automatisées. Fort d'un 
solide bagage en développement 
Full-Stack, j'associe la qualité de 
code applicatif à l'ingénierie Big Data 
(Spark, Airflow) pour transformer des 
volumes massifs de données brutes 
en solutions performantes.
Projets
Prédiction de Flux Touristiques par IA
Conception d'un pipeline Big Data 
et de modèles prédictifs à partir de 
volumes massifs de données brutes. 
Extraction de features, analyse de 
séries temporelles et optimisation 
d'algorithmes.
IABnB
Application interactive de prédiction 
immobilière. Pipeline d'ingestion de 
données (API Airbnb), nettoyage 
et entraînement d'un modèle de 
Machine Learning pour l'estimation 
de prix optimaux.
Clusterify - Clustering de Musique 
par IA
Solution de segmentation musicale 
automatisée. Extraction de données 
(API Spotify) et application 
d'algorithmes de ML (K-Means) pour 
regrouper des milliers de morceaux.
Gestion Portefeuille
Plateforme de suivi d'actifs financiers 
en temps réel. Modélisation de 
la base de données relationnelle, 
intégration de flux d'API et création 
d'un dashboard analytique.
Langues
Français
Anglais
Quentin Waroquet
Data engineer
q.waroquet@gmail.com 0647880849 Portfolio GitHub
Formation
IPSSI Mastère (Titre RNCP Niveau 7)
Big Data & Intelligence Artificielle Octobre 2024 à octobre 2026
IPSSI Bachelor (Titre RNCP Niveau 6)
Développement Fullstack & DevOps Octobre 2023 à octobre 2024
IUT de Reims Licence Professionnelle (Titre RNCP Niveau 6)
Informatique Mobile, Sécurité & Intégration Septembre 2022 — Juillet 2023
Expérience
Veolia Depuis février 2026
Prompt Engineer (Alternance)
•Conception, développement et maintenance d'extensions Chrome et de plugins 
Google Sheets intégrant des solutions d'IA d'entreprise (SecureGPT) via des API.
•Optimisation d’agents conversationnels et intégration de l'IA pour automatiser les 
processus dans les outils internes utilisés au quotidien par les équipes internes.
•Veille et collaboration avec les métiers pour le cadrage des cas d'usage IA.
DFB Septembre 2023 à février 2026
Développeur Full-Stack (Alternance)
•Développement d'une plateforme e-commerce multi-vendeurs avec modélisation 
et gestion de la base de données (Symfony, React, MySQL).
•Création d'un comparateur de produits complexe et d'un outil interne de gestion 
de flux de projets.
•Conception et gestion de l’espace Notion pour optimiser les processus de l'équipe.
Netcreative Mars 2023 à juin 2023
Développeur Full-Stack (Alternance)
•Conception, refonte et déploiement de sites internet sous WordPress, création et 
optimisation de scripts et de plugins sur mesure (PHP / JavaScript).
Compétences
Data Engineering & Big Data
PySpark, Apache Spark, Hadoop, Apache Airflow, dbt, ETL/ELT, GCP
Langages & Bases de données
Python, SQL, PostgreSQL, MongoDB, MySQL, JavaScript, TypeScript
IA Générative & Valorisation
Prompt Engineering, LLM, IA Générative, NLP, FastAPI, Streamlit, Tableau
Architecture & DevOps
Docker, Git, CI/CD (GitHub Actions), Linux`;
const LM1_TEXT = `WAROQUET Quentin22, Rue Ernestine Pinguet77100 Nanateuil-Lès-Meaux06.47.88.08.49Mail :q.waroquet@gmail.comA l’attention deSAFRAN24ans24 Rue de Calais,91300MassyNanateuil-Lès-Meaux, Le27 Juin2026
Objet :Candidature au poste d'Ingénieur Data & IA – Support & Services 4.0 (F/H) — Réf : [Numéro de l'offre si disponible]
Madame, Monsieur,
C’est avec un grand intérêt que j’ai pris connaissance de votre offre d’emploi pour le pôle Support & Services de la Division Défense de Safran Electronics & Defense. Actuellement en fin de Mastère Big Data & Intelligence Artificielle et fort de trois expériences majeures en alternance, je souhaite mettre ma double compétence en ingénierie des données et développement applicatif au service de vos projets de transformation digitale.
Mon parcours m'a permis de développer une expertise complète, à l'intersection exacte des trois piliers de votre direction:
L'ingénierie des données (Data) : J'ai conçu et déployé des architectures de données complexes et automatisé des pipelines d'extraction et de traitement (ETL) à l'aide d'outils performants comme Apache Spark et Airflow. Mon travail de mémoire sur la modélisation prédictive de flux touristiques à partir de volumes massifs de données brutes témoigne de ma capacité à structurer et valoriser la donnée à grande échelle.
L'intelligence artificielle (IA) : En tant qu'apprenti Prompt Engineer au sein de la direction DB&T de Veolia, j'évolue au cœur de l'équipe VSG en charge du développement et de l'industrialisation de la solution globale d'IA générative (SecureGPT). Cette expérience concrète m'a permis de maîtriser le développement d’applications de type RAG, l'intégration de LLM via des API et le machine learning, des compétences directement transposables à vos projets d’aide au troubleshooting ou de jumeau numérique.
Le développement Web : Mon solide bagage initial de développeur Full-Stack me confère une maîtrise avancée de Python, de JavaScript et de TypeScript. Cette agilité technique est un atout rare pour exposer efficacement vos services de données et d'IA à vos utilisateurs internes ou clients finaux.
Rejoindre Safran Electronics & Defense représente pour moi l'opportunité de m'investir au sein d'un fleuron industriel où la rigueur et l'innovation sont au cœur des enjeux de souveraineté et de performance. Mon expérience m'a appris à collaborer étroitement avec les équipes métiers, à vulgariser des concepts techniques complexes et à être force de proposition pour transformer des besoins fonctionnels en outils industriels robustes.
Disponible à l’échéance de mon contrat d’alternance en octobre 2026, je serais ravi de vous rencontrer lors d’un entretien pour vous exposer de vive voix ma motivation et la valeur opérationnelle que je peux apporter à la DSSC.
Je vous prie d’agréer, Madame, Monsieur, l’expression de mes salutations distinguées.
Quentin WAROQUET`;
const LM2_TEXT = `WAROQUET Quentin22, Rue Ernestine Pinguet77100 Nanateuil-Lès-Meaux06.47.88.08.49Mail :q.waroquet@gmail.comA l’attention de SAFRAN24 ans24 Rue de Calais,77306Montereau-sur-le-JardNanateuil-Lès-Meaux, Le 27 Juin2026
Objet :Candidature au poste d'Ingénieur Data & Prévisions Rechanges (F/H) — Réf :2026-182177
Madame, Monsieur,
C’est avec un grand intérêt que j’ai pris connaissance de votre offre d’emploi pour la Direction Prévisions et Ventes Rechanges de la Division après-vente de Safran Aircraft Engines. Actuellement en fin de Mastère Big Data & Intelligence Artificielle et fort de trois expériences réussies en alternance , je souhaite mettre mes compétences en analyse prédictive et en industrialisation de pipelines de données au service de votre équipe.
L'opportunité d'optimiser les méthodes de prévision des révisions mondiales de moteurs long-courriers résonne immédiatement avec mes récents travaux de recherche. En effet, dans le cadre de mon mémoire de fin d'études, j'ai conçu et déployé un pipeline Big Data complet ainsi que des modèles prédictifs appliqués à l'analyse de flux. Ce projet d’envergure m’a permis de manipuler d’importants volumes de données brutes, de maîtriser le feature engineering et de structurer des algorithmes de séries temporelles pour anticiper des comportements complexes. Cette rigueur méthodologique constitue une passerelle directe vers vos enjeux de modélisation du comportement client et de planification pour la supply chain.
Au-delà de cette expertise statistique, mon parcours de développeur Full-Stack et d’Ingénieur Data m'apporte une solide agilité technique pour mener à bien vos projets d'automatisation:
Maîtrise de la donnée et du code : Expert en Python et SQL, je suis parfaitement à l'aise avec la manipulation, le nettoyage et la structuration de bases de données relationnelles.
Industrialisation et Dataviz : Mon intérêt pour des solutions de pointe comme Dataiku DSS s'associe à une solide pratique d'outils de Business Intelligence tels que Power BI ou Looker Studio. Je sais concevoir des dashboards interactifs et industrialiser des indicateurs clairs, directement exploitables par les décideurs métiers.
Intégrer Safran Aircraft Engines représente pour moi l'opportunité de mettre mon esprit d'initiative au service d'un leader mondial de la haute technologie aéronautique. Habitué à évoluer au sein de grands départements technologiques (notamment la direction DB&T de Veolia) , je possède une réelle aisance relationnelle pour travailler en interface transverse avec des experts de divers horizons (programmes, marketing, partenaires internationaux).
Disponible à la fin de mon cursus en octobre 2026 , je serais ravi de vous rencontrer lors d’un entretien pour échanger sur la manière dont mes compétences techniques et mon approche analytique pourront optimiser les performances de votre division.
Je vous prie d’agréer, Madame, Monsieur, l’expression de mes salutations distinguées.
Quentin WAROQUET`;
