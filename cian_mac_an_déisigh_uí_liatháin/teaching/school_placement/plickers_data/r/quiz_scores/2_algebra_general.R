alg_EOT <- read.csv("/Users/seasta/Library/Mobile Documents/com~apple~CloudDocs/College/2020:2021/Education/ED411 - Final Year Symposium/Research Project/Plickers Data/2. Algebra/EOT-Table 1.csv")


for(i in colnames(alg_EOT)) {
  alg_EOT[4:11,i] <- as.integer(c(alg_EOT[4:11,i]==alg_EOT[[i]][3]))
}

names(alg_EOT)=alg_EOT[1,]
alg_EOT <- alg_EOT[-c(1,2,3),]

alg_first <- alg_EOT[,6:10]
alg_end <- alg_EOT[,1:5]


alg_first[] <- lapply(alg_first,as.numeric)
alg_end[] <-  lapply(alg_end,as.numeric)

max <- length(names(alg_first))

alg_first$Score <- NA
alg_end$Score <- NA
alg_first$Max <- max
alg_end$Max <- max

for(row in 1:nrow(alg_first)) {
  alg_first[row, 'Score'] = sum(alg_first[row,1:max])
  alg_end[row, 'Score'] = sum(alg_end[row,1:max])
}
alg_first$Percent <- alg_first$Score/max*100
alg_end$Percent <- alg_end$Score/max*100



alg_topics <- read.csv("/Users/seasta/Library/Mobile Documents/com~apple~CloudDocs/College/2020:2021/Education/ED411 - Final Year Symposium/Research Project/Plickers Data/2. Algebra/Topics-5C Algebra.csv")
#Extract surveys
survey_columns <- which(apply(alg_topics,2, function(x) any(grepl("Survey",x))))
alg_topic_surveys <- alg_topics[survey_columns] 
alg_topics <- alg_topics[-survey_columns]

#Convert to right/wrong
for(i in colnames(alg_topics)) {
  alg_topics[4:11,i] <- as.numeric(c(alg_topics[4:11,i]==alg_topics[[i]][3]))
}
#remove non-scores
alg_topics <- alg_topics[-c(1,2,3),]
alg_topics <- alg_topics[,-c(1,2,3,4,5)]
max <- length(names(alg_topics))

alg_topics$Score <-  NA
for(row in 1:nrow(alg_topics)) {
  alg_topics[row, 'Score'] = sum(as.numeric(alg_topics[row,1:max]))
}
alg_topics$Percent <- alg_topics$Score/max*100

