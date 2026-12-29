"
I keep the weights at a pumpkin contest.
"
Class {
	#name : 'Contest',
	#superclass : 'Object',
	#instVars : [
		'weights'
	],
	#category : 'Contest',
	#package : 'Contest'
}

{ #category : 'adding' }
Contest >> add: aText [

	weights add: (aText select: [ :each |
		each isDigit or: [ each = $. ] ]) asNumber
]

{ #category : 'initialization' }
Contest >> initialize [

	super initialize.
	weights := OrderedCollection new
]

{ #category : 'accessing' }
Contest >> size [

	^ weights size
]

{ #category : 'accessing' }
Contest >> summary [

	^ weights size printString , ' pumpkins, heaviest ' , weights max printString , ' kg'
]
