"The state before the first test. In your folder pharo:
 vm/pharo --headless Pharo.image st start.st --save --quit"

(Object << #Note slots: { #name. #text }; package: 'Aimee') install!
(Object << #Shelf slots: { #notes }; package: 'Aimee') install!
(TestCase << #ShelfTest slots: { #shelf. #heating. #valve. #paint. #tax }; package: 'Aimee') install!

Note comment: 'I am one note. I know my name, my text and the words in it.'!
Shelf comment: 'I hold notes and find those that belong together.'!
ShelfTest comment: 'I test which notes a shelf calls related.'!

!Note class methodsFor: 'instance creation'!
name: aName text: aText

	^ self new setName: aName text: aText! !

!Note methodsFor: 'accessing'!
name

	^ name! !

!Note methodsFor: 'accessing'!
words

	^ (text asLowercase allRegexMatches: '\w+') asSet! !

!Note methodsFor: 'initialization'!
setName: aName text: aText

	name := aName.
	text := aText! !

!Note methodsFor: 'printing'!
printOn: aStream

	aStream nextPutAll: name! !

!Shelf methodsFor: 'initialization'!
initialize

	super initialize.
	notes := OrderedCollection new! !

!Shelf methodsFor: 'accessing'!
noteNamed: aName

	^ notes detect: [ :each | each name = aName ]! !

!Shelf methodsFor: 'adding'!
add: aNote

	notes add: aNote! !

!Shelf methodsFor: 'adding'!
readFolder: aFolder

	| files |
	files := aFolder files select: [ :each | #( 'txt' 'md' ) includes: each extension ].
	(files sorted: [ :a :b | a basename <= b basename ]) do: [ :each |
		self add: (Note name: each basename text: each contents) ]! !

!ShelfTest methodsFor: 'running'!
setUp

	super setUp.
	shelf := Shelf new.
	heating := Note name: 'heating' text: 'Valve behind the shelf, paint peels'.
	paint := Note name: 'paint' text: 'Paint for hall and cellar'.
	valve := Note name: 'valve' text: 'Main valve behind a mirror'.
	tax := Note name: 'tax' text: 'Letter by Friday'.
	{ heating. paint. valve. tax } do: [ :each | shelf add: each ]! !
