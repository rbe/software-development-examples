"
I am one note. I know my name, my text and the words in it.
"
Class {
	#name : 'Note',
	#superclass : 'Object',
	#instVars : [
		'name',
		'text'
	],
	#category : 'Aimee',
	#package : 'Aimee'
}

{ #category : 'instance creation' }
Note class >> name: aName text: aText [

	^ self new setName: aName text: aText
]

{ #category : 'accessing' }
Note >> name [

	^ name
]

{ #category : 'printing' }
Note >> printOn: aStream [

	aStream nextPutAll: name
]

{ #category : 'initialization' }
Note >> setName: aName text: aText [

	name := aName.
	text := aText
]

{ #category : 'accessing' }
Note >> words [

	^ (text asLowercase allRegexMatches: '\w+') asSet
]
