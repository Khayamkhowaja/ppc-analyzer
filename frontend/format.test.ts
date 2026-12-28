import {test} from 'node:test'
import assert from 'node:assert/strict'
import {resultCount,metricValue} from './src/format.ts'
const money=new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'})
test('singular and plural results',()=>{
  assert.equal(resultCount(1),'1 result')
  assert.equal(resultCount(0),'0 results')
})
test('metrics distinguish missing and zero',()=>{
  assert.equal(metricValue('acos',null,money),'—')
  assert.equal(metricValue('acos',0,money),'0.00%')
  assert.equal(metricValue('roas',2.5,money),'2.50×')
  assert.equal(metricValue('spend',12,money),'$12.00')
})
