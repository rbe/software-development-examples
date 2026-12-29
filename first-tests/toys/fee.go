package fee

func lateFee(days int) int {
	if days <= 14 {
		return 0
	}
	return min((days-14)*50, 500)
}
