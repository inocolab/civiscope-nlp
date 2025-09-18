# NLP serverless

![Architecture de l'infrastructure AWS](documentation/infra_aws.svg)

## Description

Back-end serverless du projet NLP (Natural Language Processing) du Ministère de l'Ecologie.
Ce projet est basé sur la première version [du premier livrable publique](https://github.com/inocolab/nlp-mtect-analyse-citoyenne).
Cette version serverless est divisée en sept services Lambda AWS.

1. API Rest (AWS API Gateway), il y deux point de terminaison:
    - `GET /preSignedUrl` pour recevoir une URL pré-signée pour télécharger un fichier
    - `GET /results` pour récupérer les résultats de(s) l'analyse(s) du fichier téléchargé
2. S3 pour sauvegarder les fichiers CSV. Les fichiers sont gardés 3 jours puis supprimés automatiquement au-delà.
3. Lambda qui reçoit l'événement émis par le S3 lorsqu'un fichier est téléchargé. Cette fonction nettoie le fichier, 
elle convertit les lignes en utf-8 puis elle envoie les commentaires sur EventBridge en destination des lambda pre-process.
4. Lambda qualitative pre-process qui reçoit les commentaires émis par la lambda 3. 
Cette fonction est chargée d'envoyer en deux parties les commentaires sur EventBridge en destination des lambda qualitative analyse 
pour deux analyses, une d'un résumé listant les arguments favorables et une seconde listant les arguments défavorables.
5. Lambda quantitative pre-process qui reçoit les commentaires émis par la lambda 3. 
Cette fonction est chargée d'envoyer les messages en queue pour l'analyse quantitative de chacun d'entre eux.
6. Lambda qualitative analyse qui reçoit les commentaires émis par la lambda qualitative pre-process. 
Elle requête l'API de l'IA pour générer des résumés listant les arguments favorables et défavorables.
7. Lambda quantitative analyse qui reçoit les commentaires émis par la lambda quantitative pre-process.
Elle requête l'API de l'IA pour classifier le commentaire comme __positive__ __négative__ ou __toxic__.
8. Lambda qui reçoit les événements émis par les lambda qualitative analyse et quantitative analyse, 
elle sauvegarde les analyses dans une base de donnée DynamoDB.

Need : 
    make : winget install ezwinports.make
    poetry : pip3 install poetry
    aws-sam-cli : download online
run : 
sam build
sam deploy --guided --config-env dev --profile mtcet-nlp
