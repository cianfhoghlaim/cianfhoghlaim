stats_EOT <- read.csv("/Users/seasta/Library/Mobile Documents/com~apple~CloudDocs/College/2020:2021/Education/ED411 - Final Year Symposium/Research Project/Plickers Data/1. Statistics/EOT-Table 1.csv")



for(i in colnames(stats_EOT)) {
  stats_EOT[4:11,i] <- as.integer(c(stats_EOT[4:11,i]==stats_EOT[[i]][3]))
}

names(stats_EOT)=stats_EOT[1,]
stats_EOT <- stats_EOT[-c(1,2,3),]

stats_first <- stats_EOT[,6:10]
stats_end <- stats_EOT[,1:5]


stats_first[] <- lapply(stats_first,as.numeric)
stats_end[] <-  lapply(stats_end,as.numeric)

max <- length(names(stats_first))

stats_first$Score <- NA
stats_end$Score <- NA
stats_first$Max <- max
stats_end$Max <- max

for(row in 1:nrow(stats_first)) {
  stats_first[row, 'Score'] = sum(stats_first[row,1:max])
  stats_end[row, 'Score'] = sum(stats_end[row,1:max])
}
stats_first$Percent <- stats_first$Score/max*100
stats_end$Percent <- stats_end$Score/max*100

stats_topics <- read.csv("/Users/seasta/Library/Mobile Documents/com~apple~CloudDocs/College/2020:2021/Education/ED411 - Final Year Symposium/Research Project/Plickers Data/1. Statistics/General-5C Stats.csv")


for(i in colnames(stats_topics)) {
  stats_topics[4:11,i] <- as.numeric(c(stats_topics[4:11,i]==stats_topics[[i]][3]))
}

stats_topics <- stats_topics[-c(1,2,3),]
stats_topics <- stats_topics[,-c(1,2,3,4,5)]
max <- length(names(stats_topics))
stats_topics$Score <-  NA
for(row in 1:nrow(stats_topics)) {
  stats_topics[row, 'Score'] = sum(as.numeric(stats_topics[row,1:max]))
}
stats_topics$Percent <- stats_topics$Score/max*100
