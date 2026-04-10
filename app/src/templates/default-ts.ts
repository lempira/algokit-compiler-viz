export const DEFAULT_TS_CONTRACT = `import { Contract, arc4 } from '@algorandfoundation/algorand-typescript'

export default class HelloWorld extends Contract {
  @arc4.abimethod()
  public hello(name: string): string {
    return \`Hello, \${name}\`
  }
}
`;