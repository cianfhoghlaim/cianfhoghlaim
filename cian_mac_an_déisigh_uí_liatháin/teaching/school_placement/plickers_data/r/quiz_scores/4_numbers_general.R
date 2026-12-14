num_EOT <- read.csv("/Users/seasta/Library/Mobile Documents/com~apple~CloudDocs/College/2020:2021/Education/ED411 - Final Year Symposium/Research Project/Plickers Data/4. Number/EOT-Table 1.csv")

for(i in colnames(num_EOT)) {
  num_EOT[4:11,i] <- as.integer(c(num_EOT[4:11,i]==num_EOT[[i]][3]))
}

names(num_EOT)=num_EOT[1,]
num_EOT <- num_EOT[-c(1,2,3),]

num_end <- num_EOT[,1:5]
num_first <- num_EOT[,6:10]
max <- length(names(num_first))



num_first[] <- lapply(num_first,as.numeric)
num_end[] <-  lapply(num_end,as.numeric)



num_first$Score <- NA
num_end$Score <- NA
num_first$Max <- max
num_end$Max <- max

for(row in 1:nrow(num_first)) {
  num_first[row, 'Score'] = sum(num_first[row,1:max])
  num_end[row, 'Score'] = sum(num_end[row,1:max])
}
num_first$Percent <- num_first$Score/max*100
num_end$Percent <- num_end$Score/max*100



num_topics <- read.csv("/Users/seasta/Library/Mobile Documents/com~apple~CloudDocs/College/2020:2021/Education/ED411 - Final Year Symposium/Research Project/Plickers Data/4. Number/General-5C Number.csv")
#Extract surveys
survey_columns <- which(apply(num_topics,2, function(x) any(grepl("Survey",x))))
num_topic_surveys <- num_topics[survey_columns] 
num_topics <- num_topics[-survey_columns]

#Convert to right/wrong
for(i in colnames(num_topics)) {
  num_topics[4:11,i] <- as.numeric(c(num_topics[4:11,i]==num_topics[[i]][3]))
}
#remove non-scores
num_topics <- num_topics[-c(1,2,3),]
num_topics <- num_topics[,-c(1,2,3,4,5)]
max <- length(names(num_topics))

num_topics$Score <-  NA
for(row in 1:nrow(num_topics)) {
  num_topics[row, 'Score'] = sum(as.numeric(num_topics[row,1:max]))
}
num_topics$Percent <- num_topics$Score/max*100

