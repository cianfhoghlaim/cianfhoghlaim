lav_EOT <- read.csv("/Users/seasta/Library/Mobile Documents/com~apple~CloudDocs/College/2020:2021/Education/ED411 - Final Year Symposium/Research Project/Plickers Data/3. Length, Area, Volume/EOT-Table 1.csv")

for(i in colnames(lav_EOT)) {
  lav_EOT[4:11,i] <- as.integer(c(lav_EOT[4:11,i]==lav_EOT[[i]][3]))
}

names(lav_EOT)=lav_EOT[1,]
lav_EOT <- lav_EOT[-c(1,2,3),]

lav_end <- lav_EOT[,1:5]
lav_first <- lav_EOT[,6:10]
max <- length(names(lav_first))



lav_first[] <- lapply(lav_first,as.numeric)
lav_end[] <-  lapply(lav_end,as.numeric)



lav_first$Score <- NA
lav_end$Score <- NA
lav_first$Max <- max
lav_end$Max <- max

for(row in 1:nrow(lav_first)) {
  lav_first[row, 'Score'] = sum(lav_first[row,1:max])
  lav_end[row, 'Score'] = sum(lav_end[row,1:max])
}
lav_first$Percent <- lav_first$Score/max*100
lav_end$Percent <- lav_end$Score/max*100



lav_topics <- read.csv("/Users/seasta/Library/Mobile Documents/com~apple~CloudDocs/College/2020:2021/Education/ED411 - Final Year Symposium/Research Project/Plickers Data/3. Length, Area, Volume/Genral-5C Length, Area, Volume .csv")
#Extract surveys
survey_columns <- which(apply(lav_topics,2, function(x) any(grepl("Survey",x))))
lav_topic_surveys <- lav_topics[survey_columns] 
lav_topics <- lav_topics[-survey_columns]

#Convert to right/wrong
for(i in colnames(lav_topics)) {
  lav_topics[4:11,i] <- as.numeric(c(lav_topics[4:11,i]==lav_topics[[i]][3]))
}
#remove non-scores
lav_topics <- lav_topics[-c(1,2,3),]
lav_topics <- lav_topics[,-c(1,2,3,4,5)]
max <- length(names(lav_topics))

lav_topics$Score <-  NA

for(row in 1:nrow(lav_topics)) {
  lav_topics[row, 'Score'] = sum(as.numeric(lav_topics[row,1:max]))
}
lav_topics$Percent <- lav_topics$Score/max*100

